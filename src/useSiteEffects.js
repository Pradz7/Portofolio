import { useEffect } from "react";

export default function useSiteEffects() {
  useEffect(() => {
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    window.scrollTo(0, 0);

    const d = document;
    const de = d.documentElement;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const cleanups = [];
    const on = (target, type, fn, opts) => {
      target.addEventListener(type, fn, opts);
      cleanups.push(() => target.removeEventListener(type, fn, opts));
    };

    on(
      d,
      "mousemove",
      (e) => {
        de.style.setProperty("--sx", e.clientX + "px");
        de.style.setProperty("--sy", e.clientY + "px");
      },
      { passive: true },
    );

    const progress = () => {
      const h = de.scrollHeight - innerHeight;
      de.style.setProperty("--p", h > 0 ? Math.min(1, scrollY / h) : 0);
    };
    on(window, "scroll", progress, { passive: true });
    progress();

    const links = [...d.querySelectorAll(".links a")];
    const sections = links.map((a) => d.querySelector(a.getAttribute("href"))).filter(Boolean);
    const navObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            links.forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + e.target.id));
          }
        });
      },
      { rootMargin: "-45% 0px -50% 0px" },
    );
    sections.forEach((s) => navObserver.observe(s));
    cleanups.push(() => navObserver.disconnect());

    if (!reduce) {
      de.classList.add("js");
      cleanups.push(() => de.classList.remove("js"));

      const hero = d.querySelector(".hero");
      if (hero) {
        on(hero, "mousemove", (e) => {
          const r = hero.getBoundingClientRect();
          hero.style.setProperty("--mx", ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
          hero.style.setProperty("--my", ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
        });
        on(hero, "mouseleave", () => {
          hero.style.setProperty("--mx", 0);
          hero.style.setProperty("--my", 0);
        });
      }

      d.querySelectorAll("section.blk>*,.tg2,.card,.layer,.hero>*").forEach((el) => el.classList.add("rv"));
      d.querySelectorAll(".tgi").forEach((g) => {
        [...g.children].forEach((c, i) => {
          c.classList.add("rv");
          c.style.transitionDelay = i * 55 + "ms";
        });
      });
      d.querySelectorAll(".hero>*").forEach((el, i) => {
        el.style.transitionDelay = i * 110 + "ms";
      });

      const reveal = new IntersectionObserver(
        (entries) => {
          entries.forEach((e) => {
            if (e.isIntersecting) {
              e.target.classList.add("in");
              reveal.unobserve(e.target);
            }
          });
        },
        { threshold: 0.12 },
      );
      d.querySelectorAll(".rv").forEach((el) => reveal.observe(el));
      cleanups.push(() => reveal.disconnect());

      const graph = d.querySelector(".graph");
      if (graph) {
        const go = new IntersectionObserver(
          (entries, o) => {
            entries.forEach((e) => {
              if (e.isIntersecting) {
                graph.classList.add("live");
                o.disconnect();
              }
            });
          },
          { threshold: 0.25 },
        );
        go.observe(graph);
        cleanups.push(() => go.disconnect());
      }
    }

    return () => cleanups.forEach((fn) => fn());
  }, []);
}
