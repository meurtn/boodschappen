/* Lijstjes op Cloudflare: de bestanden van de app worden rechtstreeks geserveerd (zie wrangler.jsonc).
   Alleen /api/push komt hier langs; dat is dezelfde code die eerder voor Cloudflare Pages was geschreven. */
import { onRequestPost } from "./functions/api/push.js";

export default {
  async fetch(request, env){
    const url = new URL(request.url);
    if (url.pathname === "/api/push") {
      if (request.method === "POST") return onRequestPost({request, env});
      return new Response("Alleen POST", {status:405, headers:{Allow:"POST"}});
    }
    return env.ASSETS.fetch(request);
  }
};
