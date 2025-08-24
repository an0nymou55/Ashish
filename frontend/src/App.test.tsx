// src/App.test.tsx
import React from 'react';
import { render, screen } from '@testing-library/react';
import App from './App';
import { I18nextProvider } from 'react-i18next';
import i18n from './i18n';
import '@testing-library/jest-dom';



describe('App Component', () => {
  test('renders welcome message', () => {
    render(
      <I18nextProvider i18n={i18n}>
        <App />
      </I18nextProvider>
    );

    // Use the default English welcome text
    const welcomeElement = screen.getByText(/Dementia-Friendly Places/i);
    expect(welcomeElement).toBeInTheDocument();
  });
});
