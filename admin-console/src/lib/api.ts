export async function api<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`/api/admin/${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    cache: "no-store",
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed"
    );
  }

  return data as T;
}

export function formatDate(value: string) {
  return new Date(value).toLocaleString();
}

export function percentage(value: number | null) {
  return value === null
    ? "N/A"
    : `${(value * 100).toFixed(2)}%`;
}
