import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import './styles/index.css';
import { AuthProvider } from './context/AuthContext';
import { CVProvider } from './context/CVContext';
import { UIProvider } from './context/UIContext';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <CVProvider>
          <UIProvider>
            <App />
          </UIProvider>
        </CVProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);

