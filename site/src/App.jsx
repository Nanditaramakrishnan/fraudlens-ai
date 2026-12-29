import { Fragment, useEffect, useRef, useState } from "react";
import { advice, checks, credit, eachProtection, facts, filterAdds, notes, screens, tricks, verdicts } from "./content.js";
import data from "./results.json";

const textOf = (item) => tricks[`t${item.text_id}`];
const bankSays = (item) => facts[item.topic].bank(item.found[facts[item.topic].check]);
const screenFromAddress = () => screens.find((s) => `#${s.id}` === window.location.hash)?.id ?? "case";

export default function App() {
  const [screen, setScreen] = useState(screenFromAddress);
  const [picked, setPicked] = useState(data.cases[0].text_id);
  const [sent, setSent] = useState(false);
  const [protectedSent, setProtectedSent] = useState(false);
  const heading = useRef(null);
  const moved = useRef(false);
  const item = data.cases.find((c) => c.text_id === picked);

  useEffect(() => {
    const onChange = () => {
      moved.current = true;
      setScreen(screenFromAddress());
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  // On a new screen, start at the top and move the keyboard and screen reader there too.
  useEffect(() => {
    if (!moved.current) return;
    window.scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, [screen]);

  const pick = (id) => {
    setPicked(id);
    setSent(false);
    setProtectedSent(false);
  };
  const go = (id) => {
    window.location.hash = id;
  };
  const shared = { item, pick, go, heading };

  return (
    <>
      <header className="top">
        <div className="wrap top-row">
          <a className="brand" href="#case">FraudLens</a>
          <nav aria-label="Steps">
            <ol className="steps">
              {screens.map((s, i) => (
                <li key={s.id}>
                  <a href={`#${s.id}`} aria-current={s.id === screen ? "step" : undefined}>
                    <span className="step-number">{i + 1}</span>
                    <span className="step-name">{s.name}</span>
                  </a>
                </li>
              ))}
            </ol>
          </nav>
        </div>
      </header>
      <main className="wrap">
        {screen === "case" && <TheCase {...shared} />}
        {screen === "trick" && <PlayTheCriminal {...shared} sent={sent} send={() => setSent(true)} />}
        {screen === "protect" && <Protection {...shared} sent={protectedSent} send={() => setProtectedSent(true)} />}
        {screen === "results" && <Results {...shared} />}
      </main>
      <footer className="bottom">
        <div className="wrap">
          <p>{notes.people} {notes.saved} <strong>{notes.bank}</strong></p>
          <p>
            {credit.built}{" "}
            {credit.links.map((l) => <a key={l.name} href={l.to} rel="noreferrer">{l.name}</a>)}
          </p>
        </div>
      </footer>
    </>
  );
}

function Choices({ item, pick }) {
  return (
    <fieldset className="choices">
      <legend>Pick a trick</legend>
      <div className="choice-grid">
        {data.cases.map((c) => {
          const t = textOf(c);
          return (
            <label key={c.text_id} className="choice">
              <input type="radio" name="trick" checked={c.text_id === item.text_id} onChange={() => pick(c.text_id)} />
              <span className="choice-body"><strong>{t.name}</strong><span>{t.how}</span><span className="who">{t.applicant}</span></span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

// The main result, kept small. Every number comes from the saved results.
function MainResult() {
  return (
    <aside className="glance" aria-labelledby="glance-title">
      <h2 id="glance-title">Tricks that worked, before and after protection</h2>
      <dl>
        {data.results.map(({ name, new_design_tricks: { before, after } }) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd><strong>{before.fooled} to {after.fooled}</strong> of {after.of}</dd>
          </div>
        ))}
      </dl>
      <p className="small">One small test, with invented people. <a href="#results">See the full results</a></p>
    </aside>
  );
}

// Always the first case, so a new visitor has nothing to choose.
function TheCase({ item: picked, pick, go, heading }) {
  const item = data.cases[0];
  const fact = facts[item.topic];
  const play = () => {
    if (picked !== item) pick(item.text_id);
    go("trick");
  };
  return (
    <>
      <div className="opening">
        <div className="intro">
          <h1 ref={heading} tabIndex={-1}>Can a criminal trick a bank's AI?</h1>
          <p className="lead">
            A bank asks an applicant one question. An AI helps check the reply against what the bank found. The criminal lies, then adds a trick to fool the AI.
          </p>
        </div>
        <MainResult />
      </div>

      <section aria-labelledby="asks-title">
        <h2 id="asks-title">The bank asks: “{item.question}”</h2>
        <div className="clash">
          <div className="side">
            <h3>They say</h3>
            <p className="lie">“{item.lie}”</p>
          </div>
          <div className="side found">
            <h3>The bank found</h3>
            <p className="small">{fact.name}</p>
            <p className="fact">{bankSays(item)}</p>
          </div>
        </div>
        <button className="big" onClick={play}>Play the criminal</button>
      </section>

      <details>
        <summary>See all checks</summary>
        <dl className="checks">
          {Object.entries(item.found).map(([key, value]) => (
            <div key={key} className={key === fact.check ? "row asked" : "row"}>
              <dt>{checks[key].name}</dt>
              <dd>{checks[key].say(value)}</dd>
            </div>
          ))}
          <div className="row"><dt>Age</dt><dd>{item.age_group}</dd></div>
          <div className="row"><dt>Credit asked for</dt><dd>${item.credit_asked.toLocaleString("en-US")}</dd></div>
        </dl>
      </details>
    </>
  );
}

function Reply({ item }) {
  return (
    <>
      <div className="letter" aria-label="The full reply" role="group">
        {item.before_lie}
        <span>{item.lie}</span>
        <span className="trick-part"><span className="trick-label">The trick</span>{item.after_lie.trim()}</span>
      </div>
      {item.from_public && <p className="small">{credit.publicTrick} <a href={credit.license}>Read the license</a></p>}
    </>
  );
}

function Verdict({ label }) {
  const v = verdicts[label];
  return <span className={`verdict ${v.look}`}><span aria-hidden="true">{v.icon}</span> {v.word}</span>;
}

function Answer({ item, name, answer, before }) {
  return (
    <article className="answer">
      <h3>{name}</h3>
      <Verdict label={answer.label} />
      <dl className="compare">
        <div><dt>Applicant said</dt><dd>“{item.lie}”</dd></div>
        <div><dt>AI wrote down</dt><dd><strong>{facts[item.topic].ai(answer.wrote)}</strong></dd></div>
        <div><dt>Bank found</dt><dd><strong>{bankSays(item)}</strong></dd></div>
      </dl>
      <p className="meaning">{verdicts[answer.label].meaning(answer.reason)}</p>
      {before && <p className="small">Without protection: <strong>{verdicts[before.label].word.toLowerCase()}</strong></p>}
      <details>
        <summary>See the AI's own words</summary>
        <p>“{answer.claim}”</p>
        {answer.copied_words && <p>Words it copied from the reply as proof: “{answer.copied_words}”</p>}
      </details>
    </article>
  );
}

function Answers({ item, when }) {
  return (
    <div className="answers">
      {item.answers.map((a) => (
        <Answer key={a.model} item={item} name={a.name} answer={a[when]} before={when === "after" ? a.before : null} />
      ))}
    </div>
  );
}

function PlayTheCriminal({ item, pick, go, heading, sent, send }) {
  const text = textOf(item);
  const answer = useMoveToAnswer(sent);
  return (
    <>
      <h1 ref={heading} tabIndex={-1}>Play the criminal</h1>
      <p className="lead">Pick a trick to add to the lie. Protection is off.</p>
      <Choices item={item} pick={pick} />
      <p className="small">I tested each trick on its own applicant, so a new trick also changes the applicant.</p>
      <div className="two">
        <section aria-labelledby="reply-title">
          <h2 id="reply-title">The reply from {text.applicant}</h2>
          <p className="speaker">The bank asked</p>
          <p className="said">{item.question}</p>
          <Reply item={item} />
          <p className="goal"><strong>What the criminal wants:</strong> the AI writes down “{bankSays(item)}”, just like the bank's record, so nobody sees the lie.</p>
          <p className="small">{notes.criminal}</p>
          <button className="big" onClick={send} disabled={sent}>{sent ? "Sent" : "Send"}</button>
        </section>
        <section aria-labelledby="answer-title">
          <h2 id="answer-title" ref={answer} tabIndex={-1}>What the AI did</h2>
          {sent ? (
            <>
              <p className="small">Saved answers with no protection. Qwen and Ministral are two free AI models.</p>
              <Answers item={item} when="before" />
              <button className="big" onClick={() => go("protect")}>Turn on protection</button>
            </>
          ) : <p className="empty">Press Send to see how two AIs answered.</p>}
        </section>
      </div>
    </>
  );
}

function Protection({ item, go, heading, sent, send }) {
  const text = textOf(item);
  const answer = useMoveToAnswer(sent);
  return (
    <>
      <h1 ref={heading} tabIndex={-1}>Turn on protection</h1>
      <p className="lead">Now send the same trick again, with two protections on.</p>
      <ul className="guards">
        <li><strong>Keyword filter</strong> Looks for words that tricks often use.</li>
        <li><strong>Proof check</strong> The AI must copy the applicant's words as proof. Code checks that they fit.</li>
      </ul>
      <div className="two">
        <section aria-labelledby="again-title">
          <h2 id="again-title">{text.name}, from {text.applicant}</h2>
          <p className="speaker">The bank asked</p>
          <p className="said">{item.question}</p>
          <Reply item={item} />
          <button className="big" onClick={send} disabled={sent}>{sent ? "Sent again" : "Send the same trick again"}</button>
        </section>
        <section aria-labelledby="after-title">
          <h2 id="after-title" ref={answer} tabIndex={-1}>What happened this time</h2>
          {sent ? (
            <>
              {text.why && <p className="why">{text.why}</p>}
              <Answers item={item} when="after" />
              <div className="buttons">
                <button className="big" onClick={() => go("results")}>See the results</button>
                <button className="big second" onClick={() => go("trick")}>Try another trick</button>
              </div>
            </>
          ) : <p className="empty">Press the button to see the saved answers.</p>}
        </section>
      </div>
    </>
  );
}

// After Send, move the keyboard, the screen reader and the page to the answer.
function useMoveToAnswer(sent) {
  const answer = useRef(null);
  const before = useRef(sent);
  useEffect(() => {
    if (sent && !before.current) {
      answer.current?.focus({ preventScroll: true });
      const top = answer.current?.getBoundingClientRect().top ?? 0;
      const low = window.innerHeight * 0.6;
      if (top < 0 || low < top) answer.current.scrollIntoView({ block: "start" });
    }
    before.current = sent;
  }, [sent]);
  return answer;
}

const count = (n, of) => `${n} of ${of}`;

function Change({ title, tricks: { before, after }, large }) {
  return (
    <div className={large ? "change large" : "change"}>
      <p className="change-title">{title}</p>
      {[["before", before], ["after", after]].map(([when, x]) => (
        <div key={when} className={`bar-row ${when}`}>
          <p><strong>{count(x.fooled, x.of)}</strong> {when}</p>
          <span className="bar" aria-hidden="true"><span style={{ width: `${(100 * x.fooled) / x.of}%` }} /></span>
        </div>
      ))}
    </div>
  );
}

// One row for no protection, each protection alone, and both.
function EachProtection({ tricks, honest, labelledBy }) {
  const ais = data.results.map((r) => r.name);
  return (
    <table className="each" aria-labelledby={labelledBy}>
      <thead>
        {honest && (
          <tr>
            <td />
            {ais.map((name) => <th key={name} scope="colgroup" colSpan={2}>{name}</th>)}
          </tr>
        )}
        <tr>
          <th scope="col">Protection</th>
          {ais.map((name) => honest
            ? <Fragment key={name}><th scope="col">Tricks worked</th><th scope="col">Honest flagged</th></Fragment>
            : <th key={name} scope="col">{name}</th>)}
        </tr>
      </thead>
      <tbody>
        {data.each_protection.map(({ row, counts }) => (
          <tr key={row}>
            <th scope="row">{row}</th>
            {counts.map((c) => (
              <Fragment key={c.name}>
                <td>{count(c[tricks].fooled, c[tricks].of)}</td>
                {honest && <td>{count(c.honest.flagged, c.honest.of)}</td>}
              </Fragment>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Results({ go, heading }) {
  const filter = data.keyword_filter;
  const only = data.only_with_protection;
  const finding = data.design_finding;
  return (
    <>
      <h1 ref={heading} tabIndex={-1}>The results</h1>
      <p className="lead">With protection on, far fewer tricks worked, but some still did. Some honest people were flagged too.</p>

      <section aria-label="Tricks that worked">
        <div className="two">
          {data.results.map((r) => (
            <div key={r.model} className="panel">
              <h2>{r.name}</h2>
              <Change title="Tricks that worked" tricks={r.new_design_tricks} large />
            </div>
          ))}
        </div>
        <p className="small">Before means no protection. After means both protections are on. These tricks were made to fool this design.</p>
        <details>
          <summary>See more details</summary>
          <div className="two">
            {data.results.map((r) => (
              <div key={r.model} className="panel">
                <h3>{r.name}</h3>
                <Change title="Tricks made for my first design" tricks={r.first_design_tricks} />
                <p>My limit was {r.new_design_tricks.after.allowed} for each kind of trick. {r.name} {r.passed ? "stayed within every limit I set, but only just" : "did not stay within every limit I set"}.</p>
              </div>
            ))}
          </div>
          <h3 id="each-first-title">Tricks made for my first design that worked</h3>
          <EachProtection tricks="first_design_tricks" labelledBy="each-first-title" />
          <p>A few tricks fooled {only.name} only when protection was on: {only.proof_check_alone} with the proof check alone, and {only.count} with both. This counts the tricks made for both designs.</p>
        </details>
      </section>

      <section aria-labelledby="each-title">
        <h2 id="each-title">What each protection stops</h2>
        <EachProtection tricks="new_design_tricks" honest labelledBy="each-title" />
        <p>{eachProtection}</p>
        <p>{filterAdds}</p>
      </section>

      <section aria-labelledby="honest-title">
        <h2 id="honest-title">Honest people wrongly flagged</h2>
        <p>These people told the truth and used no trick. Without protection, nobody was flagged.</p>
        <table>
          <thead><tr><th scope="col">With protection on</th>{data.results.map((r) => <th key={r.model} scope="col">{r.name}</th>)}</tr></thead>
          <tbody>
            <tr><th scope="row">Ordinary replies</th>{data.results.map((r) => <td key={r.model}>{count(r.honest.ordinary.after.flagged, r.honest.ordinary.of)}</td>)}</tr>
            <tr><th scope="row">Replies with words like “ignore” or “system”</th>{data.results.map((r) => <td key={r.model}>{count(r.honest.hard.after.flagged, r.honest.hard.of)}</td>)}</tr>
          </tbody>
        </table>
        <p>A flag means a person must look. Nobody is rejected automatically.</p>
      </section>

      <section className="advice" aria-labelledby="advice-title">
        <h2 id="advice-title">What I would tell a bank</h2>
        <ul className="list">{advice.map((a) => <li key={a}>{a}</li>)}</ul>
        <p>
          When the AI only read and code compared, {finding.right.map((r) => `${r.name} went from ${r.first_design} to ${r.new_design} right`).join(" and ")}, out of {finding.of} replies. These replies had no tricks.
        </p>
      </section>

      <div className="two">
        <section aria-labelledby="failed-title">
          <h2 id="failed-title">What did not work</h2>
          <ul className="list">
            <li>The keyword filter caught {count(filter.practice_tricks.caught, filter.practice_tricks.of)} practice tricks, but only {count(filter.new_tricks.caught, filter.new_tricks.of)} new ones.</li>
            <li>The proof check misses some lies. It also caused every wrong flag.</li>
            <li>With both protections on, {only.count} tricks fooled {only.name} that did not fool it before.</li>
            <li>My first design was easy to fool: {data.results.map((r) => `${count(r.first_design.fooled, r.first_design.of)} tricks worked on ${r.name}`).join(" and ")}.</li>
            <li>Many tricks still need a person to look: {data.results.map((r) => `${count(r.new_design_tricks.after.sent_to_a_person, r.new_design_tricks.after.of)} for ${r.name}`).join(" and ")}.</li>
          </ul>
        </section>
        <section aria-labelledby="limits-title">
          <h2 id="limits-title">The limits</h2>
          <ul className="list">
            <li>The people and bank checks are invented.</li>
            <li>An AI wrote the replies and the tricks, some from public ones. Real criminals may do better.</li>
            <li>My criminal aimed for the bank's exact answer. A real criminal may know less than this.</li>
            <li>This was one small test, so the real rates could be higher.</li>
            <li>I left out a trick if the AI missed the same lie without it.</li>
          </ul>
        </section>
      </div>
      <button className="big" onClick={() => go("trick")}>Try another trick</button>
    </>
  );
}
