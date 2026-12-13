import {useMemo} from "react";
import {focusLine} from "./timeline";
import {storyLayouts, type Props} from "./StoryScenes";


function highlight(line: string) {
  return line.split(/("[^"]*"|'[^']*'|\b(?:if|elif|else|for|in|return|break|continue|def|let|const|function|while|and|or|not|None|True|False|\d+(?:\.\d+)?)\b)/g)
    .map((token, i) => i % 2 === 0 ? token :
      <span key={i} className={/^['"]/.test(token) ? "literal" : /^\d/.test(token) ? "number" : "keyword"}>{token}</span>);
}

function CodeTrace({visual, step, enter, progress}: Props) {
  const value = visual.visible_values[step];
  const focus = useMemo(() => focusLine(visual.sources, value), [visual.sources, value]);
  if (!focus) return <StepTable visual={visual} step={step} enter={enter} progress={progress}/>;
  const {source, index, score} = focus;
  const lines = source.excerpt.replace(/\t/g, "    ").split(/\r?\n/);
  const indent = Math.min(...lines.filter((line) => line.trim()).map((line) => line.search(/\S/)));
  // Leave room for wrapping long source lines without clipping the active row.
  const longest = Math.max(...lines.slice(Math.max(0, index - 6), index + 7).map((s) => s.length - indent));
  const size = Math.min(longest > 118 ? 3 : longest > 60 ? 5 : 7, lines.length);
  const start = Math.min(lines.length - size, Math.max(0, index - Math.floor(size / 2)));
  const filename = source.path.split(/[\\/]/).pop();
  return <div className="trace">
    <div className="editor">
      <div className="filename">{filename} <span>L{source.start_line}–{source.end_line}</span></div>
      <div className="lines">
        {lines.slice(start, start + size).map((raw, i) => {
          const line = raw.slice(indent);
          const active = i + start === index && score > 0;
          const fontSize = Math.max(17, Math.min(23, Math.floor(1060 / Math.max(1, line.length))));
          return <div key={i} className={"line" + (active ? " active" : "")}>
            <span className="gutter">{source.start_line + start + i}</span>
            <span style={{fontSize}} className="statement">{highlight(line)}</span>
          </div>;
        })}
      </div>
    </div>
    <div className="watch">
      <div className="kicker">Step {step + 1} / {visual.visible_values.length}</div>
      <div className="reading" style={{transform: `translateY(${12 * (1 - enter)}px)`}}>
        {score > 0 ? <>Line <b>{source.start_line + index}</b></> : value}
      </div>
    </div>
  </div>;
}

function StepTable({visual, step, enter}: Props) {
  const values = visual.visible_values;
  const start = Math.floor(step / 5) * 5;
  const rows = values.slice(start, start + 5);
  return <div className="table">
    <div className="row labels"><span>Step</span><span>Check</span><span>Outcome</span></div>
    {rows.map((row, i) => {
      const current = start + i;
      const active = current === step;
      const split = row.match(/^(.+?)(?::\s+|\s+(?:→|->)\s+)(.+)$/);
      const first = split?.[1] ?? row;
      const result = split?.[2] ?? "";
      const fail = /^(?:fail(?:s|ed|ure)?|false|invalid)\b/i.test(result);
      const pass = /^(?:pass(?:es|ed)?|true|valid)\b/i.test(result);
      return <div key={current} className={"row data" + (active ? " active" : "") + (fail ? " failure" : "")}
        style={{opacity: current > step ? 0.4 : 1, fontSize: row.length > 66 ? 21 : 26}}>
        <span className="ordinal">{String(current + 1).padStart(2, "0")}</span>
        <span style={{gridColumn: result ? undefined : "2 / 4"}}>{first}</span>
        {result && current <= step && <span className="result"
          style={{transform: `translateX(${active ? (1 - enter) * 22 : 0}px)`}}>
          {(pass || fail) && <b>{fail ? "×" : "✓"}</b>}{result}
        </span>}
      </div>;
    })}
  </div>;
}

function Formula({visual, step, enter}: Props) {
  const value = visual.visible_values[step];
  const label = value.match(/^(.+?):\s+(.+)$/);
  const expression = label?.[2] ?? value;
  const [input, ...outputs] = expression.split(/\s+→\s+/);
  const result = outputs.join(" → ");
  const scale = result ? 600 : 1040;
  const size = Math.min(62, Math.max(24, Math.floor(scale / (0.62 * Math.max(1, input.length)))));
  return <div className="formula">
    <div className="kicker">Calculation &nbsp; {step + 1} / {visual.visible_values.length}</div>
    {label && <div className="quantity">{label[1]}</div>}
    <div className="equation" style={{transform: `translateY(${(1 - enter) * 10}px)`}}>
      <div className="expression" style={{fontSize: size}}>{input.split(/(\s+[=×+÷*/−-]\s+)/g)
        .map((part, i) => i % 2 ? <span key={i}>{part}</span> : part)}</div>
      {result && <>
        <svg width="84" height="40" viewBox="0 0 84 40" fill="none" stroke="currentColor" strokeWidth="3">
          <path d="M2 20H80M62 2L80 20 62 38" strokeDasharray="140" strokeDashoffset={140 * (1 - enter)}/>
        </svg>
        <strong style={{opacity: enter, fontSize: Math.max(25, Math.min(64, 570 / result.length))}}>{result}</strong>
      </>}
    </div>
  </div>;
}

const layouts = {...storyLayouts, code_trace: CodeTrace, step_table: StepTable, formula: Formula};
export function VisualStep(props: Props) {
  const Layout = layouts[props.visual.visual_type];
  return <Layout {...props}/>;
}
