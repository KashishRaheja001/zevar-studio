import { defineCloudflareConfig } from "@opennextjs/cloudflare";

// No incremental cache, no queue: every page is prerendered at build time and the data is fetched in the browser.
export default defineCloudflareConfig();
