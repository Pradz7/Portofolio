import { useEffect, useState } from "react";

const WORDS = ["software engineer", "AI builder", "mobile developer", "web developer"];

export default function Typing() {
  const [text, setText] = useState(WORDS[0]);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let wi = 0;
    let ci = WORDS[0].length;
    let deleting = true;
    let timer;
    const tick = () => {
      if (deleting) {
        ci -= 1;
        if (ci <= 0) {
          deleting = false;
          wi = (wi + 1) % WORDS.length;
          ci = 0;
        }
      } else {
        ci += 1;
        if (ci >= WORDS[wi].length) {
          deleting = true;
          setText(WORDS[wi]);
          timer = setTimeout(tick, 2200);
          return;
        }
      }
      setText(WORDS[wi].slice(0, ci));
      timer = setTimeout(tick, deleting ? 38 : 75);
    };
    timer = setTimeout(tick, 2600);
    return () => clearTimeout(timer);
  }, []);

  return <span>{text}</span>;
}
