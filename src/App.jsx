import Background from "./components/Background.jsx";
import Nav from "./components/Nav.jsx";
import Hero from "./components/Hero.jsx";
import About from "./components/About.jsx";
import Experience from "./components/Experience.jsx";
import Stack from "./components/Stack.jsx";
import Projects from "./components/Projects.jsx";
import Education from "./components/Education.jsx";
import Ask from "./components/Ask.jsx";
import Contact from "./components/Contact.jsx";
import Footer from "./components/Footer.jsx";
import useSiteEffects from "./useSiteEffects.js";

export default function App() {
  useSiteEffects();
  return (
    <>
      <Background />
      <div className="wrap">
        <Nav />
        <Hero />
        <About />
        <Experience />
        <Stack />
        <Projects />
        <Education />
        <Ask />
        <Contact />
        <Footer />
      </div>
      <div className="spot" />
      <div className="pbar" />
    </>
  );
}
