"use client";
import type { Json } from "@/lib/api";
import { AiMeta, Card, Empty } from "./ui";

const B: Record<string, string> = { Safe: "ok", Target: "watch", Reach: "risk" };

export function AdmissionResults({ res, neet }: { res: Json; neet?: boolean }) {
  return (
    <div className="stack">
      <div className="grid g3">
        {(["Safe", "Target", "Reach"] as const).map((b) => (
          <div key={b} className="card stat pad-s"><span className="label">{b} options</span><div className="value">{res.counts[b]}</div>
            <div className="hint">{b === "Safe" ? "≥ 75% chance" : b === "Target" ? "35–75% chance" : "5–35% chance"}</div></div>
        ))}
      </div>
      {res.explanation ? (
        <Card title="What this means" actions={<AiMeta ai={res.explanation.ai} />}>
          <p>{res.explanation.summary}</p>
          <ul className="plain" style={{ marginTop: 8 }}>{res.explanation.tips.map((t: string) => <li key={t}>{t}</li>)}</ul>
        </Card>
      ) : null}
      <Card title="Suggested options" className="flush">
        {res.options.length === 0 ? <Empty title="No options in range" line="Try removing filters or a different category." /> : (
          <div className="table-wrap" style={{ maxHeight: 560 }}>
            <table className="t compact">
              <thead><tr><th>Chance</th><th>Institute</th>{neet ? <th>Course</th> : <th>Branch</th>}<th>Quota</th>
                {neet ? <th className="num">Closing rank</th> : <><th className="num">2024</th><th className="num">2025</th><th className="num">2026</th></>}<th className="num">Probability</th></tr></thead>
              <tbody>
                {res.options.map((o: Json, i: number) => (
                  <tr key={i}>
                    <td><span className={`chip ${B[o.bucket]}`}>{o.bucket}</span></td>
                    <td style={{ maxWidth: 360 }}>{o.institute}</td>
                    <td>{neet ? o.course : o.branch}</td>
                    <td className="small">{o.quota}</td>
                    {neet ? <td className="num">{o.closing_rank.toLocaleString("en-IN")}</td> :
                      ["2024", "2025", "2026"].map((y) => <td key={y} className="num">{o.closing[y]?.toLocaleString("en-IN") ?? "—"}</td>)}
                    <td className="num">{Math.round(o.probability * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <p className="small muted">{res.disclaimer}</p>
    </div>
  );
}
