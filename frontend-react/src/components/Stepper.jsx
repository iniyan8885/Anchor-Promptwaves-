import { useEffect, useState } from 'react';
import { STAGES } from '../lib/constants';

export default function Stepper({ status, runId }) {
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    if (status !== 'running') return undefined;
    setActiveIndex(0);
    let current = 0;
    const timer = setInterval(() => {
      if (current < STAGES.length - 1) {
        current += 1;
        setActiveIndex(current);
      }
    }, 260);
    return () => clearInterval(timer);
  }, [status, runId]);

  return (
    <ol className="steps" hidden={status === 'hidden'}>
      {STAGES.map((stage, idx) => {
        let cls = '';
        if (status === 'done') {
          cls = 'done';
        } else if (status === 'running') {
          if (idx < activeIndex) cls = 'done';
          else if (idx === activeIndex) cls = 'go';
        }
        return (
          <li key={stage} className={cls}>
            {stage}
          </li>
        );
      })}
    </ol>
  );
}
