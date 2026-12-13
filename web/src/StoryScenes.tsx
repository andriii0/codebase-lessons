import type {Visual} from "./timeline";
import "./story.css";

export type Props = {visual: Visual; step: number; enter: number; progress: number};

function split(value: string) {
  const match = value.match(/^(.+?):\s+(.+)$/);
  return match ? {label: match[1], text: match[2]} : {label: "", text: value};
}

function size(value: string, maximum = 76) {
  return Math.max(30, Math.min(maximum, Math.round(335 / Math.sqrt(value.length))));
}

function Seal({answer, enter}: {answer: boolean; enter: number}) {
  const points = Array.from({length: 32}, (_, i) => {
    const radius = i % 2 ? 80 : 99;
    return [104 + radius * Math.cos(i * Math.PI / 16), 104 + radius * Math.sin(i * Math.PI / 16)].join(",");
  }).join(" ");
  return <svg className="seal" viewBox="0 0 208 208" aria-hidden="true"
    style={{transform: `rotate(${(answer ? -9 : 9) * enter}deg) scale(${0.9 + enter * 0.1})`}}>
    <polygon points={points} fill="var(--stamp)" />
    <g stroke="var(--stamp-ink)" strokeWidth="15" strokeLinecap="round" strokeLinejoin="round" fill="none">
      {answer ? <path d="M60 106 91 137 149 73"/> : <>
        <path d="M75 79C75 42 138 43 138 79C138 102 104 98 104 123"/>
        <path d="M104 149v1"/>
      </>}
    </g>
  </svg>;
}

function Statement({visual, step, enter}: Props) {
  const values = visual.visible_values;
  const answer = visual.visual_type === "recap" || (visual.visual_type === "prediction" && step > 0);
  const primary = visual.visual_type === "recap" ? 0 : step;
  const value = values[primary];
  const note = step > 0 ? values[primary === 0 ? 1 : 0] : "";
  return <div className="statement-panel">
    <Seal answer={answer} enter={enter}/>
    <div className="headline">
      {note && primary !== 0 && <div className="aside">{note}</div>}
      <strong style={{fontSize: size(value), transform: `translateY(${(1 - enter) * 12}px)`}}>{value}</strong>
      {note && primary === 0 && <div className="aside">{note}</div>}
    </div>
  </div>;
}

function Context({visual, step, enter}: Props) {
  const {label, text} = split(visual.visible_values[step]);
  return <div className="context-scene">
    <div className="folio">{String(step + 1).padStart(2, "0")}</div>
    <div className="headline" style={{transform: `translateX(${(1 - enter) * 18}px)`}}>
      {label && <div className="kicker">{label}</div>}
      <strong style={{fontSize: size(text, 64)}}>{text}</strong>
    </div>
  </div>;
}

function Counter({visual, step, enter, progress}: Props) {
  const {label, text} = split(visual.visible_values[step]);
  const parts = text.match(/^([^\d]*)(\d[\d,.]*)(.*)$/);
  return <div className="counter">
    {label && <div className="kicker">{label}</div>}
    <strong style={{fontSize: size(text, 116), transform: `scale(${0.92 + 0.08 * enter})`}}>
      {parts ? <>{parts[1]}{parts[2].split("").map((digit, i) =>
        <span key={i} style={{display: "inline-block", transform: `translateY(${(1 - enter) * (i % 3 + 1) * 7}px)`}}>
          {digit}
        </span>)}{parts[3]}</> : text}
    </strong>
    <div className="ticks" aria-hidden="true">
      {Array.from({length: 41}, (_, i) =>
        <i key={i} style={{background: i <= progress * 40 ? "var(--accent)" : "var(--edge)"}}/>)}
    </div>
  </div>;
}

function Comparison({visual, step, enter}: Props) {
  return <div className="compare">
    {visual.visible_values.map((value, i) => {
      const {label, text} = split(value);
      return <div key={i} className={i === step ? "selected" : ""}>
        <div className="kicker">{i ? "B" : "A"} {label && " / " + label}</div>
        <strong style={{fontSize: size(text, 52), opacity: i === step ? enter : 1}}>
          {i > step ? "?" : text}
        </strong>
      </div>;
    })}
  </div>;
}

function Diagram({visual, step, enter}: Props) {
  const architecture = visual.visual_type === "architecture";
  return <div className={architecture ? "path components" : "path"}>
    {visual.visible_values.map((value, i) =>
      <div key={i} className={"node " + (i === step ? "selected" : i > step ? "pending" : "passed")}>
        {i > 0 && <svg className="link" viewBox="0 0 52 24" fill="none" stroke="currentColor" strokeWidth="3">
          <path d="M0 12H49M38 2l11 10-11 10" strokeDasharray="84" strokeDashoffset={i === step ? (1 - enter) * 84 : 0}/>
        </svg>}
        {architecture ? <svg className="layers" viewBox="0 0 64 58" fill="none" stroke="currentColor" strokeWidth="3">
          <path d="M3 16 32 2 61 16 32 30Z M3 28 32 42 61 28 M3 40 32 54 61 40"/>
        </svg> : <span className="node-id">{i + 1}</span>}
        <strong>{i > step && !architecture ? "…" : value.split(/(?<=_)/).map((part, index) =>
          <span key={index}>{part}<wbr/></span>)}</strong>
      </div>)}
  </div>;
}

export const storyLayouts = {
  hook: Statement, context: Context, prediction: Statement, counter: Counter,
  data_flow: Diagram, architecture: Diagram, comparison: Comparison, recap: Statement,
};
