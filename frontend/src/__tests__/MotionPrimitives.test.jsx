import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import {
  AnimatedToggle,
  GlidePillTabs,
  HoldToConfirmButton,
  ProgressActionButton,
} from '../animations/MotionPrimitives';

describe('Signature Motion Primitives', () => {
  it('toggles AnimatedToggle on click', () => {
    const onChange = vi.fn();
    render(<AnimatedToggle checked={false} onChange={onChange} label="Auto Refine" />);
    const sw = screen.getByRole('switch');
    fireEvent.click(sw);
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('switches active tab in GlidePillTabs', () => {
    const onChange = vi.fn();
    render(
      <GlidePillTabs
        activeTab="preview"
        onChange={onChange}
        tabs={[
          { id: 'preview', label: 'Preview' },
          { id: 'code', label: 'Code' },
        ]}
      />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Code/i }));
    expect(onChange).toHaveBeenCalledWith('code');
  });

  it('renders ProgressActionButton states', async () => {
    const { rerender } = render(
      <ProgressActionButton
        status="idle"
        idleLabel="Generate React Code"
        loadingLabel="Generating..."
      />
    );
    expect(screen.getByText('Generate React Code')).toBeInTheDocument();

    rerender(
      <ProgressActionButton
        status="loading"
        idleLabel="Generate React Code"
        loadingLabel="Generating..."
      />
    );
    expect(await screen.findByText('Generating...')).toBeInTheDocument();
  });

  it('renders HoldToConfirmButton and shows holding label on pointerDown', () => {
    render(
      <HoldToConfirmButton
        label="Delete Project"
        holdingLabel="Keep holding..."
        onConfirm={() => {}}
      />
    );
    const btn = screen.getByRole('button');
    expect(screen.getByText('Delete Project')).toBeInTheDocument();
    fireEvent.pointerDown(btn);
    expect(screen.getByText('Keep holding...')).toBeInTheDocument();
    fireEvent.pointerUp(btn);
    expect(screen.getByText('Delete Project')).toBeInTheDocument();
  });
});
