import path from "node:path";

import type { NextConfig } from "next";

// GitHub Pages serves the site from a subpath and cannot run a Node server,
// so that build is a static export with a base path. Vercel, which is the
// intended host, builds with none of this set and is unaffected.
const onGithubPages = process.env.GITHUB_PAGES === "true";

const nextConfig: NextConfig = {
  ...(onGithubPages
    ? {
        output: "export" as const,
        basePath: "/spotnxt-signal",
        trailingSlash: true,
        images: { unoptimized: true },
      }
    : {}),
  env: { NEXT_PUBLIC_STATIC_EXPORT: onGithubPages ? "true" : "false" },
  cacheComponents: !onGithubPages,
  partialPrefetching: !onGithubPages,
  turbopack: {
    // The repo root holds a package.json for the screenshot tooling, so say
    // plainly that this folder is the app, which is what Vercel builds.
    root: path.resolve(import.meta.dirname ?? "."),
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
