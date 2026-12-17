export function internetMode(): boolean {
  const mode = process.env.AGENTAI_ACCESS_MODE ?? "local";
  if (mode !== "local" && mode !== "internet") throw new Error("Invalid access mode");
  return mode === "internet";
}
export function publicOrigin(): string {
  const value = process.env.AGENTAI_PUBLIC_ORIGIN ?? "";
  const url = new URL(value);
  if (url.protocol !== "https:" || url.username || url.password || url.origin !== value ||
      ["localhost", "127.0.0.1"].includes(url.hostname)) throw new Error("Invalid HTTPS origin");
  return value;
}
export const sessionCookie = "__Host-agentai_session";
