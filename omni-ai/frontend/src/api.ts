// API CLIENT — mọi gọi backend đi qua đây (token tự gắn, SSE stream helper).
// SAME-ORIGIN mặc định: nginx (prod) và vite dev-proxy đều dẫn /prefix → backend,
// nên UI chạy được ở BẤT KỲ cổng nào. Muốn trỏ thẳng: set VITE_API_URL khi build/dev.
const API_BASE: string = import.meta.env.VITE_API_URL || "";

export function getToken(): string {
  return localStorage.getItem("omni_token") || "";
}
export function setToken(token: string): void {
  localStorage.setItem("omni_token", token);
}
export function clearToken(): void {
  localStorage.removeItem("omni_token");
}
export function isLoggedIn(): boolean {
  return !!getToken();
}

export async function api<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(API_BASE + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`,
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function login(username: string, password: string): Promise<void> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username, password }),
  });
  if (!res.ok) throw new Error("Sai email hoặc mật khẩu");
  const body = await res.json();
  setToken(body.access_token);
}

export async function uploadFile(path: string, file: File): Promise<any> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(API_BASE + path, {
    method: "POST",
    headers: { Authorization: `Bearer ${getToken()}` },
    body: form,
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "Upload thất bại");
  return res.json();
}

// ĐỌC SSE STREAM (chat/agent streaming) — trả từng event object
export async function streamSSE(path: string, body: any, onEvent: (event: any) => void): Promise<void> {
  const res = await fetch(API_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}` },
    body: JSON.stringify(body),
  });
  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop()!;
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data: ")) continue;
      const payload = line.slice(6);
      if (payload === "[DONE]") return;
      try {
        onEvent(JSON.parse(payload));
      } catch {
        /* bỏ qua event lỗi parse */
      }
    }
  }
}
