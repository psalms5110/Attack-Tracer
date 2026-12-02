"""Bounded, opt-in ctnetlink notification listener for an approved namespace.

No import-time socket, privilege escalation, namespace switch, sysctl change,
packet generation, dump seeding, persistence or automatic retry. The caller
must independently approve the scope and arrange any external test workload.
This is a narrow IPv4 diagnostic listener, not a lossless event collector.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import errno
import socket
import struct
import time

from .conntrack_acquisition import (
    AcquisitionError, AcquisitionScope, ClockSample, read_scope,
    _clock_sample, _check_clock,
)
from .conntrack_lifecycle import (
    EventDatagram, LifecycleError, LifecycleReplay, NEW, UPDATE, DESTROY,
    replay_ipv4_notifications,
)
from .conntrack_transport import MAX_BYTES, MAX_DATAGRAM, MAX_DATAGRAMS

SOL_NETLINK = 270
NETLINK_NETFILTER = 12
NETLINK_PKTINFO = 3
NETLINK_NO_ENOBUFS = 5
GROUP_MASK = sum(1 << (g - 1) for g in (NEW, UPDATE, DESTROY))
MAX_DURATION_NS = 30_000_000_000
MAX_TIMEOUT_OVERSHOOT_NS = 100_000_000
REQUESTED_RCVBUF = 256 * 1024
UINT64_MAX = (1 << 64) - 1


class ListenerError(ValueError):
    """No usable capture returned."""


@dataclass(frozen=True)
class NotificationCapture:
    started: ClockSample
    finished: ClockSample
    subscription_ready_ns: int
    timeout_observed_ns: int
    receive_buffer_bytes: int
    replay: LifecycleReplay = field(repr=False)
    # Successful receipt is not proof of capture completeness.
    loss_state: str = field(default="none_reported", init=False)
    capture_completeness_verified: bool = field(default=False, init=False)
    nat_validity_verified: bool = field(default=False, init=False)

    @property
    def datagram_count(self):
        return len(self.replay.datagrams)

    @property
    def observation_count(self):
        return len(self.replay.observations)


def _require_scope(expected):
    if read_scope() != expected:
        raise ListenerError("Listener scope mismatch")


def _now():
    return time.monotonic_ns()


def _tick(previous):
    value = _now()
    if type(value) is not int or not previous <= value <= UINT64_MAX:
        raise ListenerError("Listener monotonic clock inconsistent")
    return value


def _event_frame(scope, received_ns, result):
    data, ancillary, flags, sender = result
    if type(flags) is not int or flags != 0:
        raise ListenerError("Truncated or unsupported receive flags")
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_DATAGRAM:
        raise ListenerError("Invalid notification size")
    # A single exact native u32 nl_pktinfo.group is required. Neither a
    # missing group nor an unknown ancillary field may be guessed.
    if len(ancillary) != 1:
        raise ListenerError("Missing or ambiguous NETLINK_PKTINFO")
    level, kind, value = ancillary[0]
    if (level != SOL_NETLINK or kind != NETLINK_PKTINFO
            or not isinstance(value, bytes) or len(value) != 4):
        raise ListenerError("Invalid NETLINK_PKTINFO")
    group = struct.unpack("=I", value)[0]
    if group not in (NEW, UPDATE, DESTROY):
        raise ListenerError("Unexpected notification group")
    if sender != (0, 1 << (group - 1)):
        raise ListenerError("Unexpected notification sender or group mask")
    return EventDatagram(scope, group, 0, flags, received_ns, data)


def capture_ipv4_notifications(*, expected_scope: AcquisitionScope,
                               duration_ns: int):
    """Capture one fixed receiver window and replay after closing the socket.

    The window starts immediately before bind and includes subscription setup.
    subscription_ready_ns is a post-bind observation, not the exact kernel
    subscription time. No readiness callback or workload is launched here.
    IPv6 and unsupported notification shapes reject the replay; subscription
    itself is not an IPv4 filter. A timeout is only an end-of-window condition,
    not a proof that all preceding kernel events were delivered.
    """
    if (not isinstance(expected_scope, AcquisitionScope)
            or type(duration_ns) is not int
            or not 0 < duration_ns <= MAX_DURATION_NS):
        raise ListenerError("Explicit scope and bounded duration required")

    return _capture_ipv4_notifications(expected_scope=expected_scope, duration_ns=duration_ns)


def _capture_ipv4_notifications(*, expected_scope, duration_ns,
                                ready_event=None, new_event=None):
    """Internal coordinator signals; the public API remains standalone.

    Signals indicate post-bind readiness and receipt of a NEW envelope only.
    Final replay still validates all records; neither signal proves identity.
    """
    if (not isinstance(expected_scope, AcquisitionScope)
            or type(duration_ns) is not int
            or not 0 < duration_ns <= MAX_DURATION_NS):
        raise ListenerError("Explicit scope and bounded duration required")
    rows = []
    total = 0
    try:
        _require_scope(expected_scope)
        with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW,
                           NETLINK_NETFILTER) as sock:
            _require_scope(expected_scope)
            sock.setsockopt(SOL_NETLINK, NETLINK_PKTINFO, 1)
            # Never suppress ENOBUFS, even on a fresh socket.
            sock.setsockopt(SOL_NETLINK, NETLINK_NO_ENOBUFS, 0)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, REQUESTED_RCVBUF)
            if (sock.getsockopt(SOL_NETLINK, NETLINK_PKTINFO) != 1
                    or sock.getsockopt(SOL_NETLINK, NETLINK_NO_ENOBUFS) != 0):
                raise ListenerError("Required Netlink socket options unavailable")
            buffer_bytes = sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
            if type(buffer_bytes) is not int or buffer_bytes <= 0:
                raise ListenerError("Invalid receive buffer size")

            started = _clock_sample()
            begin = started.monotonic_after_ns
            deadline = begin + duration_ns
            if not 0 <= begin < deadline <= UINT64_MAX:
                raise ListenerError("Invalid capture window")
            sock.bind((0, GROUP_MASK))
            address = sock.getsockname()
            if (not isinstance(address, tuple) or len(address) != 2
                    or type(address[0]) is not int
                    or not 0 < address[0] <= 0xffffffff
                    or address[1] != GROUP_MASK):
                raise ListenerError("Unexpected subscription address")
            _require_scope(expected_scope)
            ready = _tick(begin)
            if ready >= deadline:
                raise ListenerError("Subscription consumed capture window")

            if ready_event is not None:
                ready_event.set()
            previous = ready
            while True:
                before = _tick(previous)
                if before >= deadline:
                    # Do not silently return a prefix if processing used up
                    # the window without observing the receive timeout.
                    raise ListenerError("Capture deadline reached before timeout")
                sock.settimeout((deadline - before) / 1_000_000_000)
                try:
                    result = sock.recvmsg(MAX_DATAGRAM, socket.CMSG_SPACE(4))
                except socket.timeout:
                    end_observed = _tick(before)
                    if not deadline <= end_observed <= deadline + MAX_TIMEOUT_OVERSHOOT_NS:
                        raise ListenerError("Capture timeout outside boundary")
                    break

                received = _tick(before)
                if received >= deadline:
                    raise ListenerError("Notification received at or after deadline")
                frame = _event_frame(expected_scope, received, result)
                total += len(frame.data)
                if len(rows) >= MAX_DATAGRAMS or total > MAX_BYTES:
                    raise ListenerError("Notification capture limit exceeded")
                rows.append(frame)
                if new_event is not None and frame.group == NEW:
                    new_event.set()
                previous = received

            pending_error = sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
            if pending_error == errno.ENOBUFS:
                raise ListenerError("Notification receive loss reported")
            if pending_error != 0:
                raise ListenerError("Pending notification socket error")
            _require_scope(expected_scope)

        finished = _clock_sample()
        _require_scope(expected_scope)
        _check_clock(started, finished)
        if finished.monotonic_before_ns < end_observed:
            raise ListenerError("Final clock sample precedes timeout")
        # Replay validates every header, payload and identity; no partial
        # capture is returned on unsupported or competing observations.
        replay = replay_ipv4_notifications(
            tuple(rows), expected_scope=expected_scope,
            capture_start_ns=begin, capture_end_ns=deadline,
            loss_state="none_reported",
        )
    except OSError as exc:
        if exc.errno == errno.ENOBUFS:
            raise ListenerError("Notification receive loss reported") from exc
        raise ListenerError("Notification socket I/O failed") from exc
    except (AcquisitionError, LifecycleError) as exc:
        raise ListenerError("Notification scope, clock or replay failed") from exc

    return NotificationCapture(started, finished, ready, end_observed,
                               buffer_bytes, replay)
