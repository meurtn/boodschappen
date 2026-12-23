/* Lijstjes op Cloudflare: de bestanden van de app worden rechtstreeks geserveerd (zie wrangler.jsonc).
   Alleen /api/* komt hier langs; /api/push verstuurt de pushmeldingen. */
import { onRequestPost } from "./functions/api/push.js";

export default {
  async fetch(request, env){
    const url = new URL(request.url);
    if (url.pathname === "/api/push") {
      if (request.method === "POST") return onRequestPost({request, env});
      return new Response("Alleen POST", {status:405, headers:{Allow:"POST"}});
    }
    return new Response("Niet gevonden", {status:404});
  }
};
