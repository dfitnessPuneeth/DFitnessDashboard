import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

import { AuthenticatedGymApp } from '@/auth/gym-auth'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AuthenticatedGymApp>
      <App />
    </AuthenticatedGymApp>
  </StrictMode>,
)
