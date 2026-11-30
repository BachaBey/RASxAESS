import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './styles.css';
import { site } from './lib/site.js';
import { MISSION } from './lib/protocol.js';

// index.html?demo starts the demo and the Writer's exploration on its own (handy for the pitch)
if (new URLSearchParams(location.search).has('demo')) {
  site.startDemo();
  setTimeout(() => site.sendOrder(1, MISSION.EXPLORE, 'explore'), 1500);
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
