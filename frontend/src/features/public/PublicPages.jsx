import { Link, useLocation } from 'react-router-dom'
import Brand from '../../components/Brand.jsx'

const iconPaths = {
  compass: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="m15.2 8.8-2.1 4.3-4.3 2.1 2.1-4.3 4.3-2.1Z" />
    </>
  ),
  sparkles: (
    <>
      <path d="M12 3.5 13.7 9l5.3 1.7-5.3 1.7L12 18l-1.7-5.6L5 10.7 10.3 9 12 3.5Z" />
      <path d="M18.5 16.5l.8 2.5 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.5Z" />
    </>
  ),
  target: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1.6" />
    </>
  ),
  chart: (
    <>
      <path d="M4 19h16" />
      <path d="M7 16v-4" />
      <path d="M12 16V7" />
      <path d="M17 16v-6" />
    </>
  ),
  briefcase: (
    <>
      <rect x="3.5" y="7.5" width="17" height="12" rx="2.5" />
      <path d="M9 7.5V5.8A1.8 1.8 0 0 1 10.8 4h2.4A1.8 1.8 0 0 1 15 5.8v1.7" />
      <path d="M3.5 12.5h17" />
    </>
  ),
  route: (
    <>
      <circle cx="6" cy="18" r="2.5" />
      <circle cx="18" cy="6" r="2.5" />
      <path d="M8.5 18h4a3 3 0 0 0 0-6h-1a3 3 0 0 1 0-6h4" />
    </>
  ),
  shield: (
    <>
      <path d="M12 3 5 6v6c0 4.4 3 7.7 7 9 4-1.3 7-4.6 7-9V6l-7-3Z" />
      <path d="m9 12 2 2 4-4" />
    </>
  ),
}

function Icon({ name, className = '' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      {iconPaths[name]}
    </svg>
  )
}

function PublicHeader() {
  const isLanding = useLocation().pathname === '/'

  return (
    <header className="public-header">
      <Brand />
      <nav className="public-nav" aria-label="Main navigation">
        {isLanding && (
          <>
            <a href="#platform">Platform</a>
            <a href="#how-it-works">How it works</a>
            <a href="#ai-capabilities">AI tools</a>
          </>
        )}
        <Link to="/about">About</Link>
      </nav>
      <div className="public-actions">
        <Link to="/login" className="button button-ghost">Sign in</Link>
        <Link to="/register" className="button button-header">
          Get started <span aria-hidden="true">↗</span>
        </Link>
      </div>
    </header>
  )
}

function ProductPreview() {
  return (
    <div className="hero-visual" role="img" aria-label="Illustrative preview of the CareerMate workspace with profile steps, a learning roadmap and example role matches.">
      <div className="preview-glow" aria-hidden="true" />
      <div className="product-preview" aria-hidden="true">
        <div className="preview-topbar">
          <span className="preview-window-dots"><i /><i /><i /></span>
          <span>Career workspace</span>
          <span className="preview-badge">Preview</span>
        </div>
        <div className="preview-body">
          <div className="preview-card">
            <span className="preview-label">YOUR PROFILE</span>
            <strong>Start with your strengths</strong>
            <ul className="preview-list">
              <li><span className="preview-number">01</span>Skills and interests</li>
              <li><span className="preview-number">02</span>Education and resume</li>
              <li><span className="preview-number">03</span>Career preferences</li>
            </ul>
          </div>
          <div className="preview-side">
            <div className="preview-card">
              <span className="preview-label">SKILL ROADMAP</span>
              <strong>Next steps, made clear</strong>
              <p className="preview-line"><span className="preview-dot" />Build core skills</p>
              <p className="preview-line"><span className="preview-dot" />Practice with projects</p>
              <p className="preview-line"><span className="preview-dot" />Apply with confidence</p>
            </div>
            <div className="preview-card">
              <span className="preview-label">ROLE FITS</span>
              <div className="preview-match"><span>Software Engineer</span><span className="preview-pill">Example</span></div>
              <div className="preview-match"><span>Data Analyst</span><span className="preview-pill">Example</span></div>
            </div>
          </div>
        </div>
      </div>
      <span className="preview-caption">Illustrative workspace</span>
    </div>
  )
}

export function LandingPage() {
  return (
    <div className="landing-page">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <PublicHeader />
      <nav className="landing-mobile-nav" aria-label="Quick links">
        <a href="#platform">Platform</a>
        <a href="#how-it-works">How it works</a>
        <a href="#ai-capabilities">AI tools</a>
      </nav>

      <main id="main-content">
        <section className="hero-section">
          <div className="hero-copy">
            <span className="eyebrow"><span className="eyebrow-dot" /> AI-POWERED CAREER GUIDANCE</span>
            <h1>Find your fit.<br />Move with <span className="serif-accent">confidence.</span></h1>
            <p className="hero-lede">
              CareerMate AI brings your profile, skill gaps, job matches and learning roadmap
              into one calm workspace — so every next step is based on your strengths, not guesswork.
            </p>
            <div className="hero-actions">
              <Link to="/register" className="button button-large button-brand">
                Start for free <span aria-hidden="true">↗</span>
              </Link>
              <a href="#how-it-works" className="button button-text">
                See how it works <span aria-hidden="true">↓</span>
              </a>
            </div>
            <p className="hero-trust">
              <span className="trust-check" aria-hidden="true">✓</span>
              Built for students and early-career talent
            </p>
          </div>
          <ProductPreview />
        </section>

        <section className="proof-strip" aria-label="Platform overview">
          <div><strong>3</strong><span>role-based workspaces</span></div>
          <div><strong>1</strong><span>connected career profile</span></div>
          <div><strong>AI</strong><span>guided next steps</span></div>
        </section>

        <section className="section-shell feature-section" id="platform">
          <div className="section-heading">
            <span className="eyebrow">THE PLATFORM</span>
            <h2>Everything you need to <span className="serif-accent">move forward.</span></h2>
            <p>
              One place to understand where you stand, what to build next and which opportunities
              are actually worth your time.
            </p>
          </div>
          <div className="feature-grid">
            <article className="feature-card feature-blue">
              <span className="feature-icon"><Icon name="compass" /></span>
              <span className="feature-index">01 / DIRECTION</span>
              <h3>Career clarity, built around you.</h3>
              <p>Explore paths shaped by your skills, interests and goals — not a generic list.</p>
              <Link to="/register">Explore careers <span aria-hidden="true">↗</span></Link>
            </article>
            <article className="feature-card feature-indigo">
              <span className="feature-icon"><Icon name="chart" /></span>
              <span className="feature-index">02 / PREPARATION</span>
              <h3>Know exactly what to build.</h3>
              <p>See your skill gaps and turn them into a practical learning roadmap.</p>
              <Link to="/register">Build your roadmap <span aria-hidden="true">↗</span></Link>
            </article>
            <article className="feature-card feature-sky">
              <span className="feature-icon"><Icon name="briefcase" /></span>
              <span className="feature-index">03 / OPPORTUNITY</span>
              <h3>Find roles that fit your profile.</h3>
              <p>Discover relevant jobs and keep every application moving in one place.</p>
              <Link to="/register">Find opportunities <span aria-hidden="true">↗</span></Link>
            </article>
          </div>
        </section>

        <section className="section-shell how-section" id="how-it-works">
          <div className="section-heading">
            <span className="eyebrow">HOW IT WORKS</span>
            <h2>From uncertainty to <span className="serif-accent">a clear plan.</span></h2>
            <p>Three focused steps. No scattered spreadsheets, no guesswork.</p>
          </div>
          <div className="steps-grid">
            <article className="step-card">
              <span className="step-number">01</span>
              <h3>Build your profile</h3>
              <p>Add your skills, education, resume and preferences once. Everything else starts there.</p>
            </article>
            <article className="step-card">
              <span className="step-number">02</span>
              <h3>See your gaps</h3>
              <p>Understand what a role needs and what you already bring to the table.</p>
            </article>
            <article className="step-card">
              <span className="step-number">03</span>
              <h3>Move with a plan</h3>
              <p>Follow a realistic roadmap and apply to roles that match your direction.</p>
            </article>
          </div>
        </section>

        <section className="ai-section" id="ai-capabilities">
          <div className="ai-shell">
            <div className="ai-intro">
              <span className="eyebrow">AI CAPABILITIES</span>
              <h2>Guidance that explains <span className="serif-accent">the why.</span></h2>
              <p>
                AI helps you interpret your profile, understand a role and decide your next move —
                while you stay in control of every decision.
              </p>
            </div>
            <div className="ai-grid">
              <article className="ai-card">
                <span className="ai-icon"><Icon name="sparkles" /></span>
                <div><h3>Career guidance</h3><p>Get direction grounded in your profile, not generic advice.</p></div>
              </article>
              <article className="ai-card">
                <span className="ai-icon"><Icon name="shield" /></span>
                <div><h3>Resume analysis</h3><p>See what your resume communicates clearly and what needs work.</p></div>
              </article>
              <article className="ai-card">
                <span className="ai-icon"><Icon name="target" /></span>
                <div><h3>Skill-gap insights</h3><p>Compare your skills with a role and focus on what matters.</p></div>
              </article>
              <article className="ai-card">
                <span className="ai-icon"><Icon name="route" /></span>
                <div><h3>Learning roadmap</h3><p>Turn gaps into an ordered plan you can actually follow.</p></div>
              </article>
            </div>
          </div>
        </section>

        <section className="section-shell outcomes-section">
          <div className="section-heading">
            <span className="eyebrow">BUILT FOR REAL PROGRESS</span>
            <h2>A calmer way to <span className="serif-accent">grow.</span></h2>
            <p>No invented success stories — just the experience the product is designed to give.</p>
          </div>
          <div className="outcome-grid">
            <article className="outcome-card">
              <span className="feature-icon"><Icon name="target" /></span>
              <p>Clarity before effort.</p>
              <span>Know which direction deserves your energy.</span>
            </article>
            <article className="outcome-card">
              <span className="feature-icon"><Icon name="route" /></span>
              <p>A plan, not a list.</p>
              <span>Recommendations become practical next steps.</span>
            </article>
            <article className="outcome-card">
              <span className="feature-icon"><Icon name="shield" /></span>
              <p>You stay in control.</p>
              <span>AI supports your choices; it does not make them for you.</span>
            </article>
          </div>
        </section>

        <section className="landing-cta">
          <span className="eyebrow">YOUR FUTURE ISN'T A GUESS</span>
          <h2>Start with what<br />you already have.</h2>
          <Link to="/register" className="button button-light button-large">
            Create your free account <span aria-hidden="true">↗</span>
          </Link>
        </section>
      </main>

      <footer className="public-footer">
        <div className="footer-brand">
          <Brand />
          <p>Thoughtful guidance for what comes next.</p>
        </div>
        <nav aria-label="Product navigation">
          <strong>Product</strong>
          <a href="#platform">Platform</a>
          <a href="#how-it-works">How it works</a>
          <a href="#ai-capabilities">AI tools</a>
          <Link to="/about">About</Link>
        </nav>
        <nav aria-label="Account navigation">
          <strong>Account</strong>
          <Link to="/login">Sign in</Link>
          <Link to="/register">Get started</Link>
          <Link to="/forgot-password">Reset password</Link>
        </nav>
        <div className="footer-bottom">
          <span>© 2026 CareerMate AI</span>
          <span>Built for students and early-career talent</span>
        </div>
      </footer>
    </div>
  )
}

export function AboutPage() {
  return (
    <div className="landing-page">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <PublicHeader />
      <main id="main-content" className="about-page">
        <span className="eyebrow">A LITTLE MORE CLARITY, A LOT MORE POSSIBILITY</span>
        <h1>Careers aren't straight lines.<br /><span className="serif-accent">Your guidance shouldn't be.</span></h1>
        <p>
          CareerMate AI is a career guidance and job discovery platform for students and job seekers.
          It brings your profile, career possibilities, skill development and applications into one place.
        </p>
        <div className="about-values">
          <article><span>01</span><h2>Start with you</h2><p>Your skills, education and interests shape the guidance you see.</p></article>
          <article><span>02</span><h2>Make it actionable</h2><p>Recommendations connect to practical next steps and learning plans.</p></article>
          <article><span>03</span><h2>Keep moving</h2><p>Track relevant jobs and applications as your experience grows.</p></article>
        </div>
        <Link className="button button-brand button-large" to="/register">
          Get started <span aria-hidden="true">↗</span>
        </Link>
      </main>
      <footer className="public-footer">
        <span>© 2026 CareerMate AI</span>
      </footer>
    </div>
  )
}
