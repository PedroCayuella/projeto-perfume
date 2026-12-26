import { useEffect, useState } from 'react';
import { ArrowLeftRight, Search } from 'lucide-react';
import { comparePerfumes, searchPerfumes } from '../api';
import type { CompareResponse, Perfume } from '../types';

function formatBRL(value?: number) {
  if (!value) return '—';
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });
}

interface PickerProps {
  label: string;
  selected: Perfume | null;
  onSelect: (p: Perfume) => void;
}

function PerfumePicker({ label, selected, onSelect }: PickerProps) {
  const [term, setTerm] = useState('');
  const [options, setOptions] = useState<Perfume[]>([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => {
      searchPerfumes({ q: term || undefined, limit: 8 })
        .then((res) => setOptions(res.items))
        .catch(() => setOptions([]));
    }, 180);
    return () => clearTimeout(t);
  }, [term]);

  return (
    <div className="relative space-y-2">
      <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-[#b5a998]">{label}</p>
      <div className="relative">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-500" />
        <input
          type="text"
          value={term}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 180)}
          onChange={(e) => {
            setTerm(e.target.value);
            setOpen(true);
          }}
          placeholder={selected ? `${selected.name} — ${selected.house}` : 'Digite o nome do perfume...'}
          className="w-full rounded-xl border border-white/10 bg-[#13110f] py-2.5 pl-10 pr-4 text-sm text-[#f3eee7] placeholder-stone-400 focus:border-[#c8a97e]/60 focus:outline-none"
        />
      </div>

      {open && options.length > 0 && (
        <div className="absolute z-30 mt-1 max-h-64 w-full overflow-y-auto rounded-xl border border-white/10 bg-[#151310] p-1.5 shadow-2xl">
          {options.map((p) => (
            <button
              key={p.id}
              onMouseDown={() => {
                onSelect(p);
                setTerm('');
                setOpen(false);
              }}
              className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs transition hover:bg-white/5"
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <span
                  className="h-5 w-5 shrink-0 rounded border border-white/10"
                  style={{ backgroundColor: p.visual.liquid }}
                />
                <div className="min-w-0">
                  <p className="truncate font-medium text-[#f3eee7]">{p.name}</p>
                  <p className="truncate text-[11px] text-stone-400">
                    {p.house} {p.is_brazilian ? '• 🇧🇷' : ''}
                  </p>
                </div>
              </div>
              <span className="ml-2 shrink-0 text-[11px] text-[#c8a97e]">
                ~{formatBRL(p.price_avg_brl)}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

interface CompareViewProps {
  initialA: Perfume | null;
  initialB: Perfume | null;
  onInspectPerfume: (p: Perfume) => void;
}

export function CompareView({ initialA, initialB, onInspectPerfume }: CompareViewProps) {
  const [perfumeA, setPerfumeA] = useState<Perfume | null>(initialA);
  const [perfumeB, setPerfumeB] = useState<Perfume | null>(initialB);
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (initialA) setPerfumeA(initialA);
  }, [initialA]);

  useEffect(() => {
    if (initialB) setPerfumeB(initialB);
  }, [initialB]);

  useEffect(() => {
    if (!perfumeA || !perfumeB) return;
    setLoading(true);
    comparePerfumes(perfumeA.id, perfumeB.id)
      .then(setResult)
      .catch(() => setResult(null))
      .finally(() => setLoading(false));
  }, [perfumeA, perfumeB]);

  return (
    <div className="space-y-8">
      <div className="border-b border-white/10 pb-6">
        <p className="text-[11px] uppercase tracking-[0.25em] text-[#c8a97e]">
          Duelo Olfativo & Custo-Benefício
        </p>
        <h2 className="mt-1 font-serif text-4xl font-medium text-[#f8f3eb]">
          Comparar Fragrâncias
        </h2>
        <p className="mt-1.5 max-w-2xl text-sm text-stone-400">
          Compare dois perfumes lado a lado — ideal para descobrir o quanto um nacional lembra um
          importado, quais notas compartilham e a diferença média de preço.
        </p>
      </div>

      {/* Seletores A e B */}
      <div className="grid grid-cols-1 items-end gap-4 md:grid-cols-11">
        <div className="md:col-span-5">
          <PerfumePicker label="Perfume A" selected={perfumeA} onSelect={setPerfumeA} />
        </div>
        <div className="flex justify-center pb-1.5 md:col-span-1">
          <button
            onClick={() => {
              const tmp = perfumeA;
              setPerfumeA(perfumeB);
              setPerfumeB(tmp);
            }}
            title="Inverter lados"
            className="rounded-full border border-white/15 bg-[#151310] p-2.5 text-[#c8a97e] transition hover:border-[#c8a97e]/60"
          >
            <ArrowLeftRight className="h-4 w-4" />
          </button>
        </div>
        <div className="md:col-span-5">
          <PerfumePicker label="Perfume B" selected={perfumeB} onSelect={setPerfumeB} />
        </div>
      </div>

      {loading && <p className="text-sm text-stone-400">Calculando comparativo olfativo...</p>}

      {result && !loading && (
        <div className="space-y-6">
          {/* Placar de Afinidade e Economia */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-[#12100e] p-5 text-center">
              <p className="text-[11px] uppercase tracking-[0.2em] text-stone-400">
                Similaridade Olfativa
              </p>
              <p className="mt-2 font-serif text-5xl font-semibold text-[#c8a97e]">
                {result.similarity}%
              </p>
              <p className="mt-1 text-xs text-stone-400">
                {result.shared_notes.length} nota(s) em comum
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#12100e] p-5 text-center">
              <p className="text-[11px] uppercase tracking-[0.2em] text-stone-400">
                Diferença Média Estimada
              </p>
              <p className="mt-2 font-serif text-4xl font-semibold text-emerald-300">
                {result.price_diff_brl > 0 ? formatBRL(result.price_diff_brl) : 'Mesma faixa'}
              </p>
              <p className="mt-1 text-xs text-stone-400">
                {result.cheaper_name
                  ? `${result.cheaper_name} sai mais em conta`
                  : 'Valores médios equivalentes'}
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#12100e] p-5 text-center">
              <p className="text-[11px] uppercase tracking-[0.2em] text-stone-400">
                Acordes em Comum
              </p>
              <div className="mt-3 flex flex-wrap justify-center gap-1.5">
                {result.shared_characters.length > 0 ? (
                  result.shared_characters.map((ch) => (
                    <span
                      key={ch}
                      className="rounded-full border border-[#c8a97e]/30 bg-[#c8a97e]/10 px-2.5 py-0.5 text-xs text-[#e7cfa8]"
                    >
                      {ch}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-stone-500">Perfis distintos</span>
                )}
              </div>
            </div>
          </div>

          {/* Cards Lado a Lado */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {[
              { p: result.a, exclusive: result.only_a_notes },
              { p: result.b, exclusive: result.only_b_notes },
            ].map(({ p, exclusive }) => (
              <div
                key={p.id}
                className="flex flex-col justify-between rounded-3xl border border-white/10 bg-[#12100e] p-6"
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3.5">
                      {p.image_url ? (
                        <div className="h-14 w-14 shrink-0 overflow-hidden rounded-2xl border border-white/15 bg-white p-1">
                          <img
                            src={p.image_url}
                            alt={p.name}
                            className="h-full w-full object-contain"
                          />
                        </div>
                      ) : (
                        <span
                          className="h-12 w-12 shrink-0 rounded-2xl border border-white/15 shadow-inner"
                          style={{ backgroundColor: p.visual.liquid }}
                        />
                      )}
                      <div>
                        <p className="text-[11px] uppercase tracking-[0.18em] text-[#c8a97e]">
                          {p.house} {p.is_brazilian ? '• 🇧🇷 Nacional' : ''}
                        </p>
                        <h3 className="font-serif text-2xl font-medium text-white">{p.name}</h3>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-semibold text-[#f3eee7]">
                        ~{formatBRL(p.price_avg_brl)}
                      </p>
                      <p className="text-[11px] text-stone-400">
                        {formatBRL(p.price_min_brl)} – {formatBRL(p.price_max_brl)}
                      </p>
                    </div>
                  </div>

                  <p className="text-xs leading-relaxed text-stone-300">{p.description}</p>

                  <div className="grid grid-cols-2 gap-3 border-y border-white/10 py-3 text-xs">
                    <div>
                      <span className="text-stone-500">Família:</span>
                      <p className="font-medium text-stone-200">{p.family_pt}</p>
                    </div>
                    <div>
                      <span className="text-stone-500">Uso ideal:</span>
                      <p className="font-medium text-stone-200">
                        {p.times_of_day_pt.join(', ') || 'Versátil'}
                      </p>
                    </div>
                    <div>
                      <span className="text-stone-500">Estações:</span>
                      <p className="font-medium text-stone-200">
                        {p.seasons_pt.join(', ') || 'Todas'}
                      </p>
                    </div>
                    <div>
                      <span className="text-stone-500">Categoria:</span>
                      <p className="font-medium text-stone-200">{p.price_tier ?? p.concentration_label}</p>
                    </div>
                  </div>

                  <div>
                    <p className="mb-2 text-[11px] uppercase tracking-[0.16em] text-stone-400">
                      Notas exclusivas de {p.name}
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {exclusive.slice(0, 12).map((n) => (
                        <span
                          key={n}
                          className="rounded-full border border-white/10 bg-white/[0.03] px-2.5 py-0.5 text-xs text-stone-300"
                        >
                          {n}
                        </span>
                      ))}
                      {exclusive.length === 0 && (
                        <span className="text-xs text-stone-500">Nenhuma nota exclusiva</span>
                      )}
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => onInspectPerfume(p)}
                  className="mt-5 w-full rounded-full border border-white/15 py-2 text-xs font-medium uppercase tracking-[0.15em] text-stone-200 transition hover:border-[#c8a97e] hover:text-[#c8a97e]"
                >
                  Abrir no Estúdio 3D
                </button>
              </div>
            ))}
          </div>

          {/* Notas em comum em destaque */}
          <div className="rounded-3xl border border-[#c8a97e]/25 bg-[#14110d] p-6">
            <p className="text-[11px] uppercase tracking-[0.2em] text-[#c8a97e]">
              O que conecta os dois perfumes ({result.shared_notes.length} notas em comum)
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {result.shared_notes.length > 0 ? (
                result.shared_notes.map((n) => (
                  <span
                    key={n}
                    className="rounded-full border border-[#c8a97e]/35 bg-[#c8a97e]/15 px-3 py-1 text-xs font-medium text-[#f5e3c3]"
                  >
                    {n}
                  </span>
                ))
              ) : (
                <p className="text-xs text-stone-400">
                  Eles não compartilham notas exatas, mas podem se aproximar pela família ou acordes.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
