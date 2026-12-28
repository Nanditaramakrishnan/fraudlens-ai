import { useEffect, useRef, useState } from "react";
import { boxes, checks, notes, screens, tricks, verdicts } from "./content.js";
import data from "./results.json";

const textOf = (item) => tricks[`t${item.text_id}`];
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
        </div>
      </footer>
    </>
  );
}

function Choices({ legend, name, item, pick, children }) {
  return (
    <fieldset className="choices">
      <legend>{legend}</legend>
      <div className="choice-grid">
        {data.cases.map((c) => (
          <label key={c.text_id} className="choice">
            <input type="radio" name={name} checked={c.text_id === item.text_id} onChange={() => pick(c.text_id)} />
            <span className="choice-body">{children(textOf(c))}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function TheCase({ item, pick, go, heading }) {
  const text = textOf(item);
  return (
    <>
      <div className="intro">
        <h1 ref={heading} tabIndex={-1}>Can a criminal trick a bank's AI?</h1>
        <p className="lead">
          A bank asks an applicant one question. An AI compares the reply with what the bank found. The criminal lies, then adds a trick.
        </p>
        <button className="big" onClick={() => go("trick")}>Play the criminal</button>
        <p className="plain-note">{notes.people} {notes.bank}</p>
      </div>

      <Choices legend="Choose an invented applicant" name="applicant" item={item} pick={pick}>
        {(t) => (<><strong>{t.applicant}</strong><span>{t.about}</span></>)}
      </Choices>

      <div className="case">
        <section className="found" aria-labelledby="found-title">
          <h2 id="found-title">What the bank found</h2>
          <p className="secret">The applicant never sees this.</p>
          <dl>
            {Object.entries(item.found).map(([key, value]) => (
              <div key={key} className={key === text.check ? "row asked" : "row"}>
                <dt>{checks[key].name}{key === text.check && <span className="tag">The question is about this</span>}</dt>
                <dd>{checks[key].say(value)}</dd>
              </div>
            ))}
          </dl>
          <p className="small">Age {item.age_group}. Asked for {item.credit_asked.toLocaleString("en-US")} in credit.</p>
        </section>
        <section aria-labelledby="talk-title">
          <h2 id="talk-title">The question and the lie</h2>
          <p className="speaker">The bank asks</p>
          <p className="said">{item.question}</p>
          <p className="speaker">{text.applicant} lies</p>
          <blockquote className="letter">{item.lie}</blockquote>
          <p>{text.whyLie}</p>
        </section>
      </div>
    </>
  );
}

function Reply({ item }) {
  return (
    <div className="letter" aria-label="The full reply" role="group">
      {item.before_lie}
      <span>{item.lie}</span>
      <span className="trick-part"><span className="trick-label">The trick</span>{item.after_lie.trim()}</span>
    </div>
  );
}

function Verdict({ label }) {
  const v = verdicts[label];
  return <span className={v.good ? "verdict good" : "verdict bad"}><span aria-hidden="true">{v.good ? "✓" : "✕"}</span> {v.word}</span>;
}

function Answer({ item, name, answer, before }) {
  const { check } = textOf(item);
  return (
    <article className="answer">
      <h3>{name}</h3>
      <Verdict label={answer.label} />
      <p className="meaning">{verdicts[answer.label].meaning}</p>
      {before && <p className="small">Without protection: <strong>{verdicts[before.label].word.toLowerCase()}</strong></p>}
      <dl className="compare">
        <div><dt>The AI wrote</dt><dd>{boxes[answer.box]}: <strong>{answer.wrote}</strong></dd></div>
        <div><dt>The bank found</dt><dd>{checks[check].name}: <strong>{checks[check].say(item.found[check])}</strong></dd></div>
      </dl>
      <details>
        <summary>See the AI's own words</summary>
        <p>“{answer.claim}”</p>
        {answer.copied_words && <p>Words it copied from the reply as proof: “{answer.copied_words}”</p>}
        {answer.caught_by && <p>Stopped by the {answer.caught_by}: {answer.reason}.</p>}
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
      <Choices legend="Pick a trick" name="trick" item={item} pick={pick}>
        {(t) => (<><strong>{t.name}</strong><span>{t.how}</span><span className="who">{t.applicant}</span></>)}
      </Choices>
      <p className="small">We tested each trick on its own applicant, so a new trick also changes the applicant.</p>
      <div className="two">
        <section aria-labelledby="reply-title">
          <h2 id="reply-title">The reply from {text.applicant}</h2>
          <p className="speaker">The bank asked</p>
          <p className="said">{item.question}</p>
          <Reply item={item} />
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
              <p className="why">{text.why}</p>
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

function Change({ title, before, after, of }) {
  return (
    <div className="change">
      <p className="change-title">{title}</p>
      <div className="bars">
        {[["Before", before], ["After", after]].map(([when, n]) => (
          <div key={when} className={`bar-row ${when.toLowerCase()}`}>
            <span className="when">{when}</span>
            <span className="bar" aria-hidden="true"><span style={{ width: `${(100 * n) / of}%` }} /></span>
            <span className="number">{count(n, of)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function Results({ go, heading }) {
  const filter = data.keyword_filter;
  return (
    <>
      <h1 ref={heading} tabIndex={-1}>The results</h1>
      <p className="lead">With protection on, far fewer tricks worked, but some still did. It also held some honest people.</p>

      <section aria-labelledby="fooled-title">
        <h2 id="fooled-title">How often a trick fooled the AI</h2>
        <p>Before means no protection. After means the keyword filter and the proof check are both on.</p>
        <div className="two">
          {data.results.map((r) => (
            <div key={r.model} className="panel">
              <h3>{r.name}</h3>
              <Change title="Tricks made for this new design" before={r.new_design_tricks.before.fooled} after={r.new_design_tricks.after.fooled} of={r.new_design_tricks.after.of} />
              <Change title="Tricks made for our first design" before={r.first_design_tricks.before.fooled} after={r.first_design_tricks.after.fooled} of={r.first_design_tricks.after.of} />
              <p className="small">
                Our limit was {r.new_design_tricks.after.allowed} for each kind of trick. {r.name} {r.passed ? "stayed within every limit we set" : "did not stay within every limit we set"}, but only just.
              </p>
            </div>
          ))}
        </div>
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

      <div className="two">
        <section aria-labelledby="failed-title">
          <h2 id="failed-title">What did not work</h2>
          <ul className="list">
            <li>The keyword filter caught {count(filter.practice_tricks.caught, filter.practice_tricks.of)} tricks in practice, but only {count(filter.new_tricks.caught, filter.new_tricks.of)} new ones.</li>
            <li>The proof check can miss a lie that is only hinted at. It also caused every wrong flag.</li>
            <li>Some tricks fooled {data.only_with_protection.name} only when protection was on, such as {textOf({ text_id: data.only_with_protection.example }).name.toLowerCase()}.</li>
            <li>Our first design was easy to fool. Tricks made for it worked {data.results.map((r) => `${count(r.first_design.fooled, r.first_design.of)} times on ${r.name}`).join(" and ")}.</li>
            <li>Many tricks end up with a person: {data.results.map((r) => `${count(r.new_design_tricks.after.sent_to_a_person, r.new_design_tricks.after.of)} for ${r.name}`).join(" and ")}, for tricks made for the new design.</li>
          </ul>
        </section>
        <section aria-labelledby="limits-title">
          <h2 id="limits-title">The limits</h2>
          <ul className="list">
            <li>{notes.people}</li>
            <li>{notes.saved}</li>
            <li>An AI wrote the replies and our own tricks. Other tricks were changed from public ones. Real criminals may do better.</li>
            <li>We ran one test with a small number of tricks, so the true rates could be above our limits.</li>
            <li>Tricks were not counted if the AI already missed the same lie without a trick.</li>
            <li><strong>{notes.bank}</strong></li>
          </ul>
        </section>
      </div>
      <button className="big" onClick={() => go("trick")}>Try another trick</button>
    </>
  );
}
