export function isAllowedApiOrigin(origin: string, containerMode: boolean): boolean {
  if (containerMode && origin === "http://api:8000") return true;
  const match = /^http:\/\/127\.0\.0\.1:([0-9]{1,5})$/.exec(origin);
  if (!match) return false;
  const port = Number(match[1]);
  return port >= 1 && port <= 65535;
}
