// TrendRundown: сайт (готовые страницы из папки site) + счётчики смайликов под статьями.
// /api/react?p=t/<slug>        GET  → сколько раз нажат каждый смайлик
// /api/react  {p, e}           POST → голос (один на человека и статью; можно поменять)
import { DurableObject } from "cloudflare:workers";

const EMOJI = 10;                                   // сколько смайликов под статьёй
// голосования, которые закрываются в срок (после него голос не принимается)
const CLOSES = { "x/what-is-the-meme-of-the-year-2026": Date.parse("2027-01-02T05:00:00Z") };
const PAGE_RE = /^[tx]\/[a-z0-9-]{1,90}$/;

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}

async function sha(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
}

export default {
  // Будильник: каждые 15 минут просим GitHub запустить обновление сайта (своё расписание GitHub запускает лишь раз в час).
  // Ключ GH_TOKEN хранится в секретах Cloudflare (Workers → trendrundown → Settings → Variables and Secrets).
  async scheduled(event, env, ctx) {
    if (!env.GH_TOKEN) return;
    const start = async (repo, file) => {
      const r = await fetch(`https://api.github.com/repos/feanorkurufinve1-coder/${repo}/actions/workflows/${file}/dispatches`, {
        method: "POST",
        headers: { "authorization": "Bearer " + env.GH_TOKEN, "accept": "application/vnd.github+json",
                   "user-agent": "trendrundown-timer", "x-github-api-version": "2022-11-28" },
        body: JSON.stringify({ ref: "main" }),
      });
      if (r.status !== 204) console.log("dispatch failed", repo, r.status, await r.text());
    };
    await start("trendrundown", "update.yml");
    // 27.12: и закрытую папку — раз в 30 минут (27–31 декабря — каждые 15)
    const t = new Date(event.scheduledTime);
    const often = t.getUTCMonth() === 11 && t.getUTCDate() >= 27;
    if (often || t.getUTCMinutes() % 30 === 0) await start("trendrundown-radar", "radar.yml");
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname.startsWith("www.")) {             // один адрес для Google: www.trendrundown.com → trendrundown.com
      url.hostname = url.hostname.slice(4);
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname !== "/api/react") {
      return env.ASSETS.fetch(request);
    }
    if (request.method === "GET") {
      const p = url.searchParams.get("p") || "";
      if (!PAGE_RE.test(p)) return json({ error: "bad page" }, 400);
      const stub = env.REACTIONS.get(env.REACTIONS.idFromName(p));
      return json(await stub.counts());
    }
    if (request.method === "POST") {
      let body;
      try { body = await request.json(); } catch { return json({ error: "bad json" }, 400); }
      const p = String(body.p || ""), e = Number(body.e);
      if (!PAGE_RE.test(p) || !Number.isInteger(e) || e < 0 || e >= EMOJI) return json({ error: "bad vote" }, 400);
      if (CLOSES[p] && Date.now() > CLOSES[p]) return json({ error: "closed" }, 403);
      const ip = request.headers.get("cf-connecting-ip") || "0";
      const ua = request.headers.get("user-agent") || "";
      if (/bot|crawl|spider|slurp|preview/i.test(ua)) return json({ error: "bots do not vote" }, 403);
      const voter = await sha(ip + "|" + ua + "|" + p);      // один голос с одного устройства на статью
      const stub = env.REACTIONS.get(env.REACTIONS.idFromName(p));
      return json(await stub.vote(voter, e));
    }
    return json({ error: "method" }, 405);
  },
};

export class Reactions extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
  }
  async counts() {
    const c = (await this.ctx.storage.get("counts")) || new Array(EMOJI).fill(0);
    return { counts: c };
  }
  async vote(voter, e) {
    const s = this.ctx.storage;
    const c = (await s.get("counts")) || new Array(EMOJI).fill(0);
    const prev = await s.get("v:" + voter);
    if (prev === e) return { counts: c, mine: e };
    if (prev !== undefined && c[prev] > 0) c[prev] -= 1;
    c[e] += 1;
    await s.put({ counts: c, ["v:" + voter]: e });
    return { counts: c, mine: e };
  }
}
