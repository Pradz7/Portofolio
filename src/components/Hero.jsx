import Typing from "./Typing.jsx";

export default function Hero() {
  return (
    <>
<section className="blk hero" id="about">
<div>
<div className="pill"><b>now</b>Software Engineer Intern @ LatentSpace</div>
<h1>Made Mas<br />Pradnya Prabawa</h1>
<div className="type">&gt; <Typing /><span className="cur"></span></div>
<div className="btns"><a className="btn f" href="#ask">Chat with Pr.AI</a><a className="btn" href="#projects">View projects</a><a className="btn" href="#experience">View experience</a></div>
</div>
<div className="ring"><div className="disc"><img src="/img/me.webp" alt="Portrait of Pradnya" /></div><span className="tag t2 on">Open to opportunities</span></div>
</section>
    </>
  )
}
