import { BrandMark } from "@/components/ui";
import { HeroCarousel } from "@/components/landing/Carousel";
import { LooksRail } from "@/components/landing/Looks";
import { PricingTable } from "@/components/landing/Pricing";
import { HeroText, HeroTitle, Promo } from "@/components/landing/Promo";
import { Showcase } from "@/components/landing/Showcase";
import { BrandName, LoginFromQuery, SignInButton, StartButton } from "@/components/landing/Start";
import { ThemePicker } from "@/components/ThemePicker";

// Prerendered at build time. Everything that comes from the API (text, looks, prices) is fetched in the browser.
const PIECES: { src: string; alt: string; w: number; h: number; name: string; hi: string }[] = [
  { src: "cat-necklace-set", alt: "Kundan necklace set with matching earrings and maang tikka on white fabric", w: 700, h: 933, name: "Necklace sets", hi: "हार सेट" },
  { src: "cat-earrings", alt: "Close-up of an ornate gold bridal earring with pearls", w: 700, h: 933, name: "Earrings", hi: "झुमके" },
  { src: "cat-ring", alt: "Diamond rings on a dark blue surface", w: 700, h: 467, name: "Rings", hi: "अंगूठी" },
  { src: "cat-bangles", alt: "Ornate gold bangles on a dark background", w: 700, h: 468, name: "Bangles", hi: "चूड़ियाँ" },
  { src: "cat-pendant", alt: "Gold pendant necklace with a diamond-shaped design on a dark patterned surface", w: 700, h: 700, name: "Pendants", hi: "पेंडेंट" },
  { src: "cat-bracelet", alt: "Gold bracelets on a reflective surface", w: 700, h: 1050, name: "Bracelets", hi: "ब्रेसलेट" },
];

export default function Landing() {
  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <Promo />
      <header className="top">
        <div className="wrap top-inner">
          <nav className="nav-left" aria-label="Primary">
            <a href="#pieces">Pieces</a>
            <a href="#looks">Looks</a>
            <a href="#how">How it works</a>
          </nav>
          <a className="brand" href="/" aria-label="Home"><span className="mark"><BrandMark /></span><span className="wordmark"><BrandName /></span></a>
          <div className="nav-right">
            <a className="link" href="#pricing">Pricing</a>
            <SignInButton />
            <StartButton className="btn small" variant="cta" />
          </div>
        </div>
      </header>

      <main id="main">
        <section className="hero" aria-label="Introduction">
          <div className="wrap hero-grid">
            <div className="hero-copy">
              <HeroTitle />
              <HeroText />
              <div className="hero-cta">
                <StartButton className="btn gold" variant="cta" />
                <a className="btn outline-gold" href="#looks">See the looks</a>
              </div>
              <p className="hero-note">No studio, no model, no photographer. Most photos are ready in about a minute.</p>
            </div>
            <HeroCarousel />
          </div>
        </section>

        <div className="strip" aria-label="Pieces we photograph">
          <div className="wrap strip-inner"><span>Necklaces</span><i></i><span>Earrings</span><i></i><span>Rings</span><i></i><span>Bangles</span><i></i><span>Bracelets</span><i></i><span>Pendants</span><i></i><span>Anklets</span><i></i><span>Maang tikka</span></div>
        </div>

        <section className="facts" id="facts" aria-labelledby="facts-h">
          <div className="wrap">
            <div className="sec-head">
              <h2 id="facts-h">Customers now look at your jewellery online before they walk into your shop</h2>
              <p className="muted">Your photographs are your shop window. These figures are from a PTI report published in YourStory, 18 October 2025.</p>
            </div>
            <ul className="fact-list">
              <li><b className="fact-num">73%</b><p>of Indian consumers begin their product discovery online, even for jewellery. 53% still go to a store to close the purchase.</p><small>FICCI–Deloitte report, as cited by PTI</small></li>
              <li><b className="fact-num">8–10%</b><p>of India&apos;s jewellery sales already happen online, and over 85% still happen in stores. Online is growing faster than stores.</p><small>Industry estimate quoted by PTI</small></li>
              <li><b className="fact-num">$91bn</b><p>is the size of India&apos;s jewellery market in 2025, forecast to reach $146bn by 2030.</p><small>Market size and forecast as reported by PTI</small></li>
            </ul>
            <p className="fact-source"><a href="https://yourstory.com/2025/10/indias-gold-rush-goes-digital-as-consumers-warm-up" target="_blank" rel="noopener noreferrer">Read the source: India&apos;s gold rush goes digital as consumers warm up to the idea of buying jewellery online</a></p>
          </div>
        </section>

        <section className="wrap pieces" id="pieces" aria-labelledby="pieces-h">
          <div className="sec-head">
            <h2 id="pieces-h">Every piece you sell</h2>
            <p className="muted">From a single ring to a full bridal set. Choose the piece, add your photo, and we handle the rest.</p>
          </div>
          <ul className="arches">
            {PIECES.map((p) => (
              <li key={p.src}>
                <StartButton className="" ><span className="arch-img"><img src={`/img/${p.src}.webp`} alt={p.alt} width={p.w} height={p.h} loading="lazy" /></span><span className="name">{p.name}</span><span className="deva" lang="hi">{p.hi}</span></StartButton>
              </li>
            ))}
          </ul>
        </section>

        <section className="looks" id="looks" aria-labelledby="looks-h">
          <div className="wrap">
            <div className="sec-head on-dark">
              <h2 id="looks-h">Eight looks, one photo</h2>
              <p>Each look is tuned for the way jewellery is really sold: on pure white for marketplaces, on a bust, on a model, on silk, or close enough to count the stones.</p>
            </div>
            <LooksRail />
            <p className="rail-note">Sample photography showing the style of each look.</p>
          </div>
        </section>

        <section className="wrap how" id="how" aria-labelledby="how-h">
          <h2 id="how-h">Three steps, no equipment</h2>
          <ol className="steps">
            <li><h3>Upload a photo</h3><p>Any angle, any light. A phone photo at the counter is enough, even with the bust and the price tag in it.</p></li>
            <li><h3>Choose a look</h3><p>Clean studio, macro detail, flat lay, bridal editorial and more, in the size you need for your catalogue, Instagram or a story.</p></li>
            <li><h3>Download the photo</h3><p>High-resolution files, ready for your website, your WhatsApp catalogue and your ads.</p></li>
          </ol>
        </section>

        <section className="fidelity" aria-labelledby="fid-h">
          <div className="wrap fid-grid">
            <figure className="fid-photo">
              <img src="/img/feature-detail.webp" width={1300} height={868} loading="lazy" alt="Kundan necklace and earring set with white gemstones displayed on a dark mirrored surface" />
              <figcaption>Every stone, setting and link matters to the customer who buys it.</figcaption>
            </figure>
            <div>
              <h2 id="fid-h">Your design stays exactly as it is</h2>
              <p>Customers buy the piece they see. So every render is compared against your original photo, and if something has drifted we try again. If we still can&apos;t match it, you are not charged.</p>
              <dl className="kept">
                <div><dt>Stones</dt><dd>The same count, cut and colour, in the same arrangement.</dd></div>
                <div><dt>Metal</dt><dd>Antique gold stays antique gold. Oxidised silver stays oxidised.</dd></div>
                <div><dt>Chain and motifs</dt><dd>Every link, drop, clasp and filigree line.</dd></div>
                <div><dt>Scale</dt><dd>Proportions that match the real piece, not a prettier one.</dd></div>
              </dl>
            </div>
          </div>
        </section>

        <Showcase />

        <section className="pricing" id="pricing" aria-labelledby="price-h">
          <div className="wrap">
            <h2 id="price-h">Pay for photos, not subscriptions</h2>
            <p className="pricing-sub">One credit makes one Standard photo. Premium photos use two credits and are compared against a second render. Credits never expire.</p>
            <PricingTable />
          </div>
        </section>

        <section className="wrap faq" id="faq" aria-labelledby="faq-h">
          <h2 id="faq-h">Questions jewellers ask</h2>
          <div className="faq-list">
            <details><summary>What kind of photo works best?</summary><p>A sharp, well-lit photo where the whole piece is visible. Phone photos are fine. The background doesn&apos;t matter, because we replace it.</p></details>
            <details><summary>How long does it take?</summary><p>Most photos take under a minute. Premium photos take a little longer because they are rendered twice and compared. You can leave the page and come back; finished photos wait in My photos.</p></details>
            <details><summary>What if the piece looks different in the result?</summary><p>Tell us from My photos with Report a problem and we will review it. Photos that fail our match check are never charged.</p></details>
            <details><summary>Which pieces can I photograph?</summary><p>Necklaces and necklace sets, earrings, rings, bangles, bracelets, pendants, anklets and maang tikka.</p></details>
            <details><summary>Can I get the photo in other sizes?</summary><p>Yes. Choose Catalogue (3:4), Instagram (1:1), Lookbook (16:9) or Story (9:16) when you create the photo.</p></details>
          </div>
        </section>

        <section className="closing" aria-labelledby="close-h">
          <img src="/img/closing.webp" alt="" width={1300} height={1625} loading="lazy" />
          <div className="wrap closing-inner">
            <h2 id="close-h">Your next catalogue is one photo away</h2>
            <StartButton className="btn gold" />
          </div>
        </section>
      </main>

      <footer className="foot">
        <div className="wrap foot-inner">
          <span className="wordmark"><BrandName /></span>
          <span>AI photoshoots for jewellers</span>
          <span className="muted-gold">Sample photography by Pexels photographers</span>
        </div>
      </footer>
      <ThemePicker />
      <LoginFromQuery />
    </>
  );
}
