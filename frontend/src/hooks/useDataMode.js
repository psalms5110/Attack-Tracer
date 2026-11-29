import { useLocation } from 'react-router-dom';
import { modeFromSearch } from '../utils/dataMode';

export const useDataMode = () => modeFromSearch(useLocation().search);
