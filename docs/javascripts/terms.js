/*
 * Links like Wikipedia's: the first mention of a term on a page links to the place that explains it. A term is a word
 * or phrase of the text ("receiver", case-insensitive) or an option, header or command in `code` (`device_paths`,
 * exact). Not linked: mentions on the page the term points to, in headings, code blocks and existing links.
 *
 * Targets are paths of the site (as in the address bar after /barcode-server/<version>/), with an anchor. `make docs`
 * checks that each one exists (scripts/check-terms.py), so keep the TERMS block valid JSON.
 */

// in a scope of its own: the scripts of the site share the global one
(() => {
  // TERMS-BEGIN
  const TERMS = {
    "text": {
      "receiver": "how-it-works/#passing-the-events-on",
      "receivers": "how-it-works/#passing-the-events-on",
      "queue": "how-it-works/#passing-the-events-on",
      "grabs": "how-it-works/#taking-the-scanner",
      "grab": "how-it-works/#taking-the-scanner",
      "US layout": "reference/input/",
      "server API": "reference/api/",
      "udev rule": "guides/exclusive-access/#a-udev-rule"
    },
    "code": {
      "devices": "configuration/#which-scanners-it-reads",
      "device_paths": "configuration/#which-scanners-it-reads",
      "server.host": "configuration/#the-server",
      "server.port": "configuration/#the-server",
      "server.api_token": "configuration/#the-server",
      "retry_interval": "configuration/#delivery",
      "drop_event_queue_after": "configuration/#delivery",
      "Drop-Event-Queue": "reference/api/#parameters",
      "X-Auth-Token": "reference/api/#parameters",
      "Client-ID": "reference/api/#parameters",
      "http.url": "configuration/#http-requests",
      "http.headers": "configuration/#http-requests",
      "http.method": "configuration/#http-requests",
      "mqtt.topic": "configuration/#mqtt",
      "mqtt.qos": "configuration/#mqtt",
      "mqtt.retain": "configuration/#mqtt",
      "mqtt.client_id": "configuration/#mqtt",
      "stats.port": "configuration/#other-options",
      "log_level": "configuration/#other-options",
      "barcode-server run": "reference/cli/#barcode-server-run",
      "barcode-server config": "reference/cli/#barcode-server-config",
      "PUID": "guides/docker/#the-scanners-and-their-permissions",
      "PGID": "guides/docker/#the-scanners-and-their-permissions"
    }
  };
  // TERMS-END

  const SKIP = "pre, a, h1, h2, h3, h4, h5, h6, .headerlink";

  function escape(text) {
    return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  // the root of this version of the site, from the theme's link to the home page (/barcode-server/dev/, or / in a preview)
  function siteRoot() {
    const home = document.querySelector("a.md-logo");
    return home ? new URL(home.getAttribute("href"), location.href) : new URL("/", location.href);
  }

  function link(root, target, child) {
    const a = document.createElement("a");
    a.href = new URL(target, root).href;
    a.className = "bcs-term";
    a.append(child);
    return a;
  }

  function linkPage() {
    const article = document.querySelector(".md-content article");
    if (!article) return;
    const root = siteRoot();
    const page = (path) => path.replace(/index\.html$/, "");
    const here = page(location.pathname);
    const onThisPage = (target) => page(new URL(target, root).pathname) === here;

    // config keys and commands in code, by their exact text
    const linkedCode = new Set();
    for (const code of article.querySelectorAll("code")) {
      if (code.closest(SKIP)) continue;
      const key = code.textContent.trim();
      const target = TERMS.code[key];
      if (!target || linkedCode.has(key) || onThisPage(target)) continue;
      linkedCode.add(key);
      code.replaceWith(link(root, target, code.cloneNode(true)));
    }

    // words and phrases of the text, longest first, case-insensitive, whole words
    const lookup = Object.fromEntries(Object.entries(TERMS.text).map(([k, v]) => [k.toLowerCase(), v]));
    const phrases = Object.keys(lookup).sort((a, b) => b.length - a.length);
    const pattern = new RegExp(`\\b(${phrases.map(escape).join("|")})\\b`, "i");
    const linked = new Set();
    const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT, {
      acceptNode: (node) =>
        node.parentElement.closest(SKIP + ", code") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (let node of nodes) {
      let match;
      while (node && (match = pattern.exec(node.nodeValue))) {
        const phrase = match[1].toLowerCase();
        const target = lookup[phrase];
        const end = match.index + match[1].length;
        if (linked.has(phrase) || onThisPage(target)) {
          // look on behind this mention
          node = end < node.nodeValue.length ? node.splitText(end) : null;
          continue;
        }
        linked.add(phrase);
        const word = node.splitText(match.index);
        const rest = word.length > match[1].length ? word.splitText(match[1].length) : null;
        word.replaceWith(link(root, target, word.cloneNode()));
        node = rest;
      }
    }
  }

  // on every page, also those loaded without a reload (navigation.instant)
  if (typeof document$ !== "undefined") {
    document$.subscribe(linkPage);
  } else {
    document.addEventListener("DOMContentLoaded", linkPage);
  }
})();
