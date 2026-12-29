export const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
export const TENANT = 'walmart-us';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  headers.set('X-Tenant-ID', TENANT);
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  const res = await fetch(`${API}${path}`, {...options, headers});
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export const api = {
  summary: () => request<any>('/dashboard/summary'),
  runs: () => request<any[]>('/recon-runs'),
  definitions: () => request<any[]>('/recon-definitions'),
  sources: () => request<any[]>('/sources'),
  exceptions: () => request<any[]>('/exceptions'),
  execute: (id: number) => request<any>(`/recon-runs/${id}/execute`, {method: 'POST'}),
  resolveException: (id: number, note: string) => request<any>(`/exceptions/${id}/resolve`, {method: 'POST', body: JSON.stringify({status:'RESOLVED', resolution_note: note})}),
};
