const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');

export const API_BASE_URL = rawBaseUrl;

/**
 * Resolve an API path against VITE_API_BASE_URL in production builds,
 * or keep it relative in local development so Vite's proxy handles it.
 */
export function apiUrl(path) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  return rawBaseUrl ? `${rawBaseUrl}${normalizedPath}` : normalizedPath;
}

/**
 * Resolve a WebSocket path against VITE_API_BASE_URL (ws/wss) in production,
 * or fall back to window.location.host in local development.
 */
export function wsUrl(path) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  if (rawBaseUrl) {
    const wsBase = rawBaseUrl.replace(/^http:/i, 'ws:').replace(/^https:/i, 'wss:');
    return `${wsBase}${normalizedPath}`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}${normalizedPath}`;
}
