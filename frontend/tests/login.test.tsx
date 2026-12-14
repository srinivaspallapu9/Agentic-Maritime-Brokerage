import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../src/App';
import { AuthProvider } from '../src/context/AuthContext';
import { LoginPage } from '../src/pages/auth/LoginPage';
import { AuthResponse, User, UserRole } from '../src/types';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock('../src/services/api', () => ({
  default: apiMocks,
}));

vi.mock('../src/pages/admin/AdminDashboard', () => ({
  AdminDashboard: () => <div>Admin dashboard content</div>,
}));

vi.mock('../src/pages/customer/CustomerDashboard', () => ({
  CustomerDashboard: () => <div>Customer dashboard content</div>,
}));

let profileUser: User;

const createUser = (role: UserRole): User => ({
  id: role === 'ADMIN' ? 'admin-id' : 'customer-id',
  email: role === 'ADMIN' ? 'admin@freightquote.ai' : 'customer@demo.com',
  full_name: role === 'ADMIN' ? 'Brokerage Administrator' : 'Customer Shipper',
  company_name: 'FreightQuote Test',
  phone: null,
  country: null,
  role,
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
});

const createAuthResponse = (role: UserRole): AuthResponse => ({
  access_token: `${role.toLowerCase()}-token`,
  token_type: 'bearer',
  role,
  user_id: role === 'ADMIN' ? 'admin-id' : 'customer-id',
  full_name: role === 'ADMIN' ? 'Brokerage Administrator' : 'Customer Shipper',
  email: role === 'ADMIN' ? 'admin@freightquote.ai' : 'customer@demo.com',
});

const LocationProbe = () => {
  const location = useLocation();
  return <output data-testid="current-path">{location.pathname}</output>;
};

const renderLoginPage = () =>
  render(
    <MemoryRouter initialEntries={['/login']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/admin/dashboard" element={<div>Admin dashboard content</div>} />
          <Route path="/customer/dashboard" element={<div>Customer dashboard content</div>} />
          <Route path="/signup" element={<div>Signup</div>} />
        </Routes>
        <LocationProbe />
      </AuthProvider>
    </MemoryRouter>,
  );

const renderAppAt = (path: string, role: UserRole) => {
  profileUser = createUser(role);
  localStorage.setItem('fq_token', `${role.toLowerCase()}-token`);
  localStorage.setItem('fq_user', JSON.stringify(profileUser));
  window.history.replaceState({}, '', path);
  return render(<App />);
};

describe('FreightQuote authentication flow', () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.replaceState({}, '', '/login');
    profileUser = createUser('CUSTOMER');

    apiMocks.get.mockImplementation(async (path: string) => {
      if (path === '/auth/me') return { data: profileUser };
      return { data: {} };
    });
    apiMocks.post.mockImplementation(async (_path: string, payload: { email: string }) => {
      const role = payload.email === 'admin@freightquote.ai' ? 'ADMIN' : 'CUSTOMER';
      profileUser = createUser(role);
      return { data: createAuthResponse(role) };
    });
  });

  it('signs in an admin with one submit and routes to the admin dashboard', async () => {
    const user = userEvent.setup();
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'admin@freightquote.ai');
    await user.type(screen.getByLabelText('Password'), 'AdminPass123!');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByText('Admin dashboard content')).toBeInTheDocument();
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    expect(apiMocks.get).toHaveBeenCalledWith('/auth/me', {
      headers: { Authorization: 'Bearer admin-token' },
    });
  });

  it('signs in a customer with one submit and routes to the customer dashboard', async () => {
    const user = userEvent.setup();
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'CustomerPass123!');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByText('Customer dashboard content')).toBeInTheDocument();
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['Customer Shippers', 'customer@demo.com', 'CustomerPass123!', 'Customer dashboard content'],
    ['Admin Operations', 'admin@freightquote.ai', 'AdminPass123!', 'Admin dashboard content'],
  ])('authenticates the %s demo option on its first click', async (label, email, password, dashboard) => {
    const user = userEvent.setup();
    renderLoginPage();

    await user.click(screen.getByRole('button', { name: label }));

    expect(await screen.findByText(dashboard)).toBeInTheDocument();
    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    expect(apiMocks.post).toHaveBeenCalledWith('/auth/login', { email, password });
  });

  it('shows an incorrect-credentials error without redirecting', async () => {
    const user = userEvent.setup();
    apiMocks.post.mockRejectedValueOnce(
      Object.assign(new Error('Unauthorized'), {
        isAxiosError: true,
        response: { status: 401 },
      }),
    );
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'wrong-password');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password');
    expect(screen.getByTestId('current-path')).toHaveTextContent('/login');
    expect(apiMocks.get).not.toHaveBeenCalled();
  });

  it('explains inactive or unauthorized accounts without exposing server details', async () => {
    const user = userEvent.setup();
    apiMocks.post.mockRejectedValueOnce(
      Object.assign(new Error('Forbidden'), {
        isAxiosError: true,
        response: { status: 403, data: { detail: 'internal traceback text' } },
      }),
    );
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'CustomerPass123!');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'This account is inactive or not authorized to sign in',
    );
    expect(screen.getByRole('alert')).not.toHaveTextContent('internal traceback text');
    expect(screen.getByTestId('current-path')).toHaveTextContent('/login');
  });

  it('shows a service error without exposing server details', async () => {
    const user = userEvent.setup();
    apiMocks.post.mockRejectedValueOnce(
      Object.assign(new Error('Server error'), {
        isAxiosError: true,
        response: { status: 500, data: { detail: 'internal traceback text' } },
      }),
    );
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'CustomerPass123!');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable');
    expect(screen.getByRole('alert')).not.toHaveTextContent('internal traceback text');
  });

  it('validates missing credentials and malformed email before making a request', async () => {
    const user = userEvent.setup();
    renderLoginPage();

    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Enter both your work email and password');

    await user.type(screen.getByLabelText('Work Email Address'), 'not-an-email');
    await user.type(screen.getByLabelText('Password'), 'password');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(screen.getByRole('alert')).toHaveTextContent('Enter a valid work email address');
    expect(apiMocks.post).not.toHaveBeenCalled();
  });

  it('shows network errors and permits retry', async () => {
    const user = userEvent.setup();
    apiMocks.post.mockRejectedValueOnce(
      Object.assign(new Error('Network Error'), { isAxiosError: true }),
    );
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'CustomerPass123!');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not connect to the brokerage service');
    await user.click(screen.getByRole('button', { name: 'Sign In to Brokerage' }));

    expect(await screen.findByText('Customer dashboard content')).toBeInTheDocument();
    expect(apiMocks.post).toHaveBeenCalledTimes(2);
  });

  it('blocks rapid duplicate submits and shows the in-progress label', async () => {
    const user = userEvent.setup();
    let resolveLogin: (response: { data: AuthResponse }) => void = () => undefined;
    apiMocks.post.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveLogin = resolve;
        }),
    );
    renderLoginPage();

    await user.type(screen.getByLabelText('Work Email Address'), 'customer@demo.com');
    await user.type(screen.getByLabelText('Password'), 'CustomerPass123!');
    const form = screen.getByRole('form', { name: 'Brokerage sign in' });
    fireEvent.submit(form);
    fireEvent.submit(form);

    expect(apiMocks.post).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Signing in...' })).toBeDisabled();

    resolveLogin({ data: createAuthResponse('CUSTOMER') });
    expect(await screen.findByText('Customer dashboard content')).toBeInTheDocument();
  });

  it('restores a persisted session from the backend after a page refresh', async () => {
    renderAppAt('/admin/dashboard', 'ADMIN');

    expect(await screen.findByText('Admin dashboard content')).toBeInTheDocument();
    expect(apiMocks.get).toHaveBeenCalledWith('/auth/me', {
      headers: { Authorization: 'Bearer admin-token' },
    });
  });

  it('clears the session on logout and prevents further protected access', async () => {
    const user = userEvent.setup();
    renderAppAt('/customer/dashboard', 'CUSTOMER');

    expect(await screen.findByText('Customer dashboard content')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /sign out/i }));

    await waitFor(() => expect(window.location.pathname).toBe('/login'));
    expect(localStorage.getItem('fq_token')).toBeNull();
  });

  it('redirects customers away from admin routes', async () => {
    renderAppAt('/admin/dashboard', 'CUSTOMER');

    expect(await screen.findByText('Customer dashboard content')).toBeInTheDocument();
    expect(window.location.pathname).toBe('/customer/dashboard');
  });

  it('keeps admins in the admin portal when they open a customer route', async () => {
    renderAppAt('/customer/dashboard', 'ADMIN');

    expect(await screen.findByText('Admin dashboard content')).toBeInTheDocument();
    expect(window.location.pathname).toBe('/admin/dashboard');
  });
});
