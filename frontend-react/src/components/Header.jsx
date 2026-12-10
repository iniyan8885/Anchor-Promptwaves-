import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { fetchProfile } from '../lib/api';

function AnchorIcon() {
  return (
    <svg viewBox="0 0 24 24">
      <g fill="none" strokeWidth="1.8" strokeLinecap="round">
        <circle cx="12" cy="5" r="2" />
        <path d="M12 7v14M7 11h10M4 14c0 4 4 7 8 7s8-3 8-7" />
      </g>
    </svg>
  );
}

export default function Header() {
  const { pathname } = useLocation();
  const [mode, setMode] = useState('');

  useEffect(() => {
    let active = true;
    fetchProfile()
      .then((d) => {
        if (!active) return;
        setMode(
          d.synthetic
            ? 'Synthetic rehearsal · locally signed'
            : d.mode === 'demo'
              ? 'Fictional demo data'
              : `${d.mode} mode`
        );
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const isJudge = pathname === '/judge';
  const isResearch = pathname === '/' || pathname === '/research';

  return (
    <header>
      <div className="brand">
        <AnchorIcon />
        ANCHOR
      </div>
      <span id="mode">{mode}</span>
      <nav>
        <Link to="/research" className={isResearch ? 'on' : ''}>
          Research
        </Link>
        <Link to="/judge" className={isJudge ? 'on' : ''}>
          Judge workspace
        </Link>
      </nav>
    </header>
  );
}
