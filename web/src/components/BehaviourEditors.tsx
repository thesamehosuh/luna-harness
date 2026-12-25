import { useState } from "react";
import { Plus, RotateCcw, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Select";
import { thresholdLabel, type BehaviourBundle, type DecisionPolicy, type WakeCondition } from "@/lib/luna-api";

const input = "w-full rounded-xl border border-border bg-background/70 px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/40";
const tabs = ["Reactions", "Wake prompts", "Jev judgments", "Custom conditions"] as const;

export function BehaviourEditors({ behaviour, decision, onDecision, reactions, onReactions, prompts, onPrompts }: {
  behaviour: BehaviourBundle;
  decision: DecisionPolicy;
  onDecision: (value: DecisionPolicy) => void;
  reactions: BehaviourBundle["reactions"];
  onReactions: (value: BehaviourBundle["reactions"]) => void;
  prompts: NonNullable<BehaviourBundle["wake_prompts"]>;
  onPrompts: (value: NonNullable<BehaviourBundle["wake_prompts"]>) => void;
}) {
  const [tab, setTab] = useState<typeof tabs[number]>("Reactions");
  const [emoji, setEmoji] = useState("");
  const [emojiError, setEmojiError] = useState("");
  const [search, setSearch] = useState("");
  const updateRule = (id: string, patch: Partial<WakeCondition>) => onDecision({
    ...decision, rules: decision.rules.map(rule => rule.id === id ? { ...rule, ...patch } : rule),
  });
  const updateQuestion = (id: string, patch: DecisionPolicy["questions"][string]) => onDecision({
    ...decision, questions: { ...decision.questions, [id]: { ...decision.questions[id], ...patch } },
  });

  return <section className="my-6 min-w-0" aria-label="Behaviour customization">
    <div className="flex flex-wrap gap-1 border-b border-border pb-2" role="group" aria-label="Behaviour editors">
      {tabs.map(name => <Button key={name} size="sm" ghost={tab !== name} aria-pressed={tab === name} onClick={() => setTab(name)}>{name}</Button>)}
    </div>
    <div className="pt-5">
      {tab === "Reactions" && <div className="space-y-4">
        <p className="max-w-2xl text-sm text-muted-foreground">Choose emoji and define when Jev should use each</p>
        {reactions.allowed.length === 0 && <p className="py-2 text-sm text-muted-foreground">Reactions are off. Add an emoji to build your palette.</p>}
        <div className="space-y-3">
          {reactions.allowed.map((value, index) => <div key={value} className="flex items-start gap-3 border-b border-border/60 pb-3">
            <span className="flex h-11 w-10 shrink-0 items-center justify-center text-2xl" aria-hidden="true">{value}</span>
            <label className="min-w-0 flex-1 text-xs text-muted-foreground">When to use {value}
              <textarea className={`${input} mt-1 min-h-20 resize-y`} maxLength={12000}
                value={reactions.criteria?.[value] ?? behaviour.reaction_defaults?.[value] ?? ""}
                placeholder="Describe when this reaction fits"
                onChange={e => onReactions({ ...reactions, criteria: { ...reactions.criteria, [value]: e.target.value } })} /></label>
            <Button ghost size="sm" className="mt-5" aria-label={`Remove reaction ${value}`} onClick={() => {
              const criteria = { ...reactions.criteria };
              delete criteria[value];
              onReactions({ allowed: reactions.allowed.filter((_, i) => i !== index), criteria });
            }}><Trash2 className="h-4 w-4" /></Button>
          </div>)}
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <label className="text-xs text-muted-foreground">New reaction
            <input className={`${input} mt-1 max-w-44`} placeholder="Paste an emoji" value={emoji} maxLength={32} onChange={e => { setEmoji(e.target.value); setEmojiError(""); }} /></label>
          <Button outlined size="sm" disabled={!emoji.trim()} onClick={() => {
            const value = emoji.trim();
            if (/\s/.test(value) || reactions.allowed.includes(value)) { setEmojiError("Choose one emoji not already in the palette"); return; }
            onReactions({ ...reactions, allowed: [...reactions.allowed, value] }); setEmoji("");
          }} prefix={<Plus />}>Add reaction</Button>
        </div>
        {emojiError && <p role="alert" className="text-sm text-destructive">{emojiError}</p>}
        <p className="text-xs text-muted-foreground">Requires Telegram reaction support for the chosen emoji</p>
      </div>}

      {tab === "Wake prompts" && <div className="space-y-5">
        <p className="text-sm text-muted-foreground">Instructions sent after Jev selects a text wake</p>
        {(["directed", "message"] as const).map(kind => <div key={kind} className="space-y-2">
          <div className="flex items-center justify-between gap-3"><label htmlFor={`wake-${kind}`} className="text-sm font-medium">{kind === "directed" ? "When someone addresses your companion" : "When your companion joins in"}</label>
            <Button ghost size="sm" disabled={prompts[kind] === undefined} aria-label={`Reset ${kind} wake prompt`} onClick={() => { const next = { ...prompts }; delete next[kind]; onPrompts(next); }} prefix={<RotateCcw />}>Use default</Button></div>
          <textarea id={`wake-${kind}`} className={`${input} min-h-36 resize-y leading-relaxed`} maxLength={12000} value={prompts[kind] ?? behaviour.wake_prompt_defaults?.[kind] ?? ""} onChange={e => onPrompts({ ...prompts, [kind]: e.target.value })} />
        </div>)}
        <p className="text-xs text-muted-foreground">Use <code dir="ltr">{"{contribution_type}"}</code> for the selected kind of contribution</p>
      </div>}

      {tab === "Jev judgments" && <div className="space-y-4">
        <p className="text-sm text-muted-foreground">Edit each question and rubric used by the wake thresholds below</p>
        <label className="block text-xs text-muted-foreground">Find a judgment<input className={`${input} mt-1`} placeholder="Search reaction, privacy, timing…" value={search} onChange={e => setSearch(e.target.value)} /></label>
        {!behaviour.question_defaults?.length && <p className="text-sm text-muted-foreground">Judgment defaults are unavailable. Refresh after updating the backend.</p>}
        {behaviour.question_defaults?.filter(q => `${q.id} ${q.instructions}`.toLowerCase().includes(search.toLowerCase())).map(q => {
          const patch = decision.questions[q.id];
          const criteria = patch?.criteria ?? q.criteria;
          return <details key={q.id} className="rounded-xl border border-border p-4">
            <summary className="cursor-pointer text-sm font-medium">{thresholdLabel(q.id)} <span className="ml-2 text-xs font-normal text-muted-foreground">{patch ? "Customized" : "Default"}</span></summary>
            <div className="mt-4 space-y-3">
              <label className="block text-xs text-muted-foreground">Question prompt<textarea className={`${input} mt-1 min-h-32 resize-y leading-relaxed`} maxLength={12000} value={patch?.instructions ?? q.instructions} onChange={e => updateQuestion(q.id, { instructions: e.target.value })} /></label>
              {q.id === "reaction_emoji" ? <p className="text-xs text-muted-foreground">Edit emoji choices and meanings in Reactions</p> : <div className="grid gap-3 sm:grid-cols-2">
                {Object.entries(criteria).map(([key, value]) => <label key={key} className="text-xs text-muted-foreground">{q.type === "score" ? `Score ${key}` : key}
                  <textarea className={`${input} mt-1 min-h-20 resize-y`} maxLength={12000} value={value} onChange={e => updateQuestion(q.id, { criteria: Array.isArray(criteria) ? criteria.map((v, i) => i === Number(key) ? e.target.value : v) : { ...criteria, [key]: e.target.value } })} /></label>)}
              </div>}
              <Button ghost size="sm" disabled={!patch} onClick={() => { const next = { ...decision.questions }; delete next[q.id]; onDecision({ ...decision, questions: next }); }} prefix={<RotateCcw />}>Reset judgment</Button>
            </div>
          </details>;
        })}
      </div>}

      {tab === "Custom conditions" && <div className="space-y-4">
        <p className="max-w-2xl text-sm text-muted-foreground">Yes/no questions Jev must pass before a wake proceeds</p>
        {!decision.rules.length && <p className="py-2 text-sm text-muted-foreground">No custom conditions yet</p>}
        {decision.rules.map(rule => <fieldset key={rule.id} className="space-y-3 rounded-xl border border-border p-4">
          <legend className="px-1 text-sm">{rule.name || "New condition"}</legend>
          <div className="flex flex-wrap items-center gap-3"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={rule.enabled} onChange={e => updateRule(rule.id, { enabled: e.target.checked })} />Enabled</label>
            <Button ghost size="sm" className="ml-auto" aria-label={`Remove condition ${rule.name}`} onClick={() => onDecision({ ...decision, rules: decision.rules.filter(r => r.id !== rule.id) })} prefix={<Trash2 />}>Remove condition</Button></div>
          <label className="block text-xs text-muted-foreground">Condition name<input className={`${input} mt-1`} value={rule.name} onChange={e => updateRule(rule.id, { name: e.target.value })} /></label>
          <label className="block text-xs text-muted-foreground">Question Jev must answer yes to<textarea className={`${input} mt-1 min-h-24 resize-y`} value={rule.instructions} maxLength={12000} placeholder="Refer to candidate.text, recent_messages, or luna_recent_activity" onChange={e => updateRule(rule.id, { instructions: e.target.value })} /></label>
          <div className="grid gap-3 sm:grid-cols-2"><div className="text-xs text-muted-foreground"><span className="mb-1 block">Apply to</span><Select label="Apply to" value={rule.action} options={[{ value: "both", label: "Text wakes and reactions" }, { value: "message", label: "Text wakes" }, { value: "reaction", label: "Reactions" }]} onValueChange={value => updateRule(rule.id, { action: value as WakeCondition["action"] })} /></div>
            <label className="text-xs text-muted-foreground">Minimum yes probability (0 to 1)<input className={`${input} mt-1 tabular-nums`} type="number" min={0} max={1} step={0.05} value={rule.threshold} onChange={e => updateRule(rule.id, { threshold: e.target.valueAsNumber })} /></label></div>
        </fieldset>)}
        <Button outlined size="sm" disabled={decision.rules.length >= 30} onClick={() => onDecision({ ...decision, rules: [...decision.rules, { id: crypto.randomUUID(), name: "New condition", instructions: "", action: "both", threshold: 0.8, enabled: true }] })} prefix={<Plus />}>Add condition</Button>
      </div>}
    </div>
  </section>;
}
