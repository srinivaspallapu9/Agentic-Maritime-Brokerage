import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { Button } from '../src/components/common/Button';

describe('Harbor Heritage Button Component', () => {
  it('renders primary button with correct Harbor Heritage styling tokens', () => {
    render(<Button variant="primary">Evaluate Corridor</Button>);
    const button = screen.getByRole('button', { name: 'Evaluate Corridor' });
    expect(button).toBeInTheDocument();
    expect(button.className).toContain('bg-[#527C78]');
    expect(button.className).toContain('text-white');
    expect(button.className).toContain('hover:bg-[#426965]');
  });

  it('renders secondary button with white background, dark text, and stone grey border', () => {
    render(<Button variant="secondary">Cancel Demand</Button>);
    const button = screen.getByRole('button', { name: 'Cancel Demand' });
    expect(button).toBeInTheDocument();
    expect(button.className).toContain('bg-white');
    expect(button.className).toContain('text-[#243746]');
    expect(button.className).toContain('border-[#D9D7D0]');
  });

  it('renders destructive button with maritime red styling tokens', () => {
    render(<Button variant="danger">Suspend Account</Button>);
    const button = screen.getByRole('button', { name: 'Suspend Account' });
    expect(button).toBeInTheDocument();
    expect(button.className).toContain('bg-[#B5473C]');
    expect(button.className).toContain('text-white');
    expect(button.className).toContain('hover:bg-[#9F382E]');
  });

  it('enforces visible disabled styling with #E7E5DF background and #77756F text', () => {
    render(<Button disabled>Inactive Action</Button>);
    const button = screen.getByRole('button', { name: 'Inactive Action' });
    expect(button).toBeDisabled();
    expect(button.className).toContain('disabled:bg-[#E7E5DF]');
    expect(button.className).toContain('disabled:text-[#77756F]');
    expect(button.className).toContain('disabled:border-[#D9D7D0]');
  });

  it('renders loading spinner and disables button when loading=true', () => {
    render(<Button loading>Processing</Button>);
    const button = screen.getByRole('button', { name: 'Processing' });
    expect(button).toBeDisabled();
    expect(button.querySelector('svg.animate-spin')).toBeInTheDocument();
  });

  it('fires onClick handler when clicked while enabled', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Submit</Button>);
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
