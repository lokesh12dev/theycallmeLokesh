// Guestbook endpoint for the Vercel deployment (mirrors serve.py locally).
// In-memory store: entries live as long as the function instance stays warm.
// The seed entry below matches guestbook.json used by the local server.
const seed = [
  {
    id: 1,
    created_at: "2026-12-12T00:00:00+00:00",
    name: "M. Lokesh",
    origin: "Chennai, India",
    referral: "the maker",
    message:
      "Every ghost of a memory finds its sanctuary here. Leave yours — the room remembers.",
  },
];

let store = null;

function readBody(req) {
  return new Promise((resolve) => {
    if (req.body !== undefined && req.body !== null) {
      resolve(typeof req.body === "string" ? safeParse(req.body) : req.body);
      return;
    }
    let data = "";
    req.on("data", (chunk) => (data += chunk));
    req.on("end", () => resolve(safeParse(data || "{}")));
    req.on("error", () => resolve({}));
  });
}

function safeParse(text) {
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

module.exports = async (req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Headers", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");

  if (req.method === "OPTIONS") {
    res.status(204).end();
    return;
  }
  if (!store) store = seed.map((e) => ({ ...e }));

  if (req.method === "GET" || req.method === "HEAD") {
    const body = JSON.stringify(store);
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Content-Range", "0-0/*");
    res.status(200).send(req.method === "HEAD" ? undefined : body);
    return;
  }

  if (req.method === "POST") {
    const payload = await readBody(req);
    const rows = Array.isArray(payload) ? payload : [payload];
    const inserted = [];
    for (const row of rows) {
      const entry = {
        id: store.reduce((m, e) => Math.max(m, e.id || 0), 0) + 1,
        created_at: new Date().toISOString(),
        name: String((row && row.name) || "").slice(0, 200),
        origin: String((row && row.origin) || "").slice(0, 200),
        referral: String((row && row.referral) || "").slice(0, 200),
        message: String((row && row.message) || "").slice(0, 2000),
      };
      store.push(entry);
      inserted.push(entry);
    }
    const prefer = String(req.headers.prefer || "").toLowerCase();
    if (prefer.includes("return=representation")) {
      res.setHeader("Content-Type", "application/json; charset=utf-8");
      res.status(201).send(JSON.stringify(inserted));
    } else {
      res.status(201).send("");
    }
    return;
  }

  res.status(405).send("");
};
