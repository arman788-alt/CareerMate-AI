import { Link } from 'react-router-dom'

export default function Brand({ light = false }) {
  return <Link to="/" className={`brand ${light ? 'brand-light' : ''}`} aria-label="CareerMate AI home">
    <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
    <span>CareerMate<span className="brand-ai"> AI</span></span>
  </Link>
}
