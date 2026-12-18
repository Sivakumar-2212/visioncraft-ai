import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from '../App';

describe('VisionCraft AI App', () => {
  it('renders landing page hero and pipeline demo', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>
    );
    expect(screen.getByText(/Turn Any UI Screenshot Into/i)).toBeInTheDocument();
    expect(screen.getByText(/Live Pipeline Inspection/i)).toBeInTheDocument();
  });
});
