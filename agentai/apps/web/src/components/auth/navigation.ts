"use client";
// Authentication changes invalidate the entire browser document, including cached RSC redirects.
// An absolute same-origin URL deliberately uses a full navigation at this security boundary.
export function navigateAfterAuth(path: "/" | "/nauka" | "/konto" | "/logowanie" | "/logowanie?changed=1") {
  window.location.replace(new URL(path, window.location.origin).href);
}
