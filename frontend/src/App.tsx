import { useEffect, useState } from 'react';
import {
  ArrowLeftRight,
  Bookmark,
  BookmarkCheck,
  Moon,
  RotateCw,
  Search,
  Sun,
  Sunset,
} from 'lucide-react';
import {
  getFilters,
  getPerfumesBatch,
  getShelfRecommendations,
  getSimilarPerfumes,
  searchPerfumes,
} from './api';
import { CompareView } from './components/CompareView';
import { PerfumeBottle3D } from './components/PerfumeBottle3D';
import { Shelf3D } from './components/Shelf3D';
import type { FiltersResponse, Perfume, SimilarMatch } from './types';

const SHELF_STORAGE_KEY = 'projeto-perfume:shelf-v1';

function formatBRL(value?: number) {
  if (!value) return '—';
  return value.toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
    maximumFractionDigits: 0,
  });
}

function PerfumeThumb({ perfume, size = 'md' }: { perfume: Perfume; size?: 'sm' | 'md' }) {
  const cls = size === 'sm' ? 'h-9 w-9' : 'h-11 w-11';
  if (perfume.image_url) {
    return (
      <div className={`${cls} shrink-0 overflow-hidden rounded-xl border border-white/10 bg-white p-0.5`}>
        <img
          src={perfume.image_url}
          alt={perfume.name}
          loading="lazy"
          className="h-full w-full object-contain"
        />
      </div>
    );
  }
  return (
    <span
      className={`${cls} shrink-0 rounded-xl border border-white/10 shadow-inner`}
      style={{ backgroundColor: perfume.visual.liquid }}
    />
  );
}

export default function App() {
  const [tab, setTab] = useState<'explore' | 'compare' | 'shelf'>('explore');
  const [filters, setFilters] = useState<FiltersResponse | null>(null);
  const [query, setQuery] = useState('');
  const [selectedFamily, setSelectedFamily] = useState('');
  const [selectedSeason, setSelectedSeason] = useState('');
  const [selectedTime, setSelectedTime] = useState('');
  const [onlyBrazilian, setOnlyBrazilian] = useState(false);

  const [perfumes, setPerfumes] = useState<Perfume[]>([]);
  const [total, setTotal] = useState(0);
  const [loadingList, setLoadingList] = useState(true);

  const [selected, setSelected] = useState<Perfume | null>(null);
  const [similar, setSimilar] = useState<SimilarMatch[]>([]);
  const [loadingSimilar, setLoadingSimilar] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);

  const [compareA, setCompareA] = useState<Perfume | null>(null);
  const [compareB, setCompareB] = useState<Perfume | null>(null);

  const [shelfIds, setShelfIds] = useState<string[]>(() => {
    try {
      const raw = localStorage.getItem(SHELF_STORAGE_KEY);
      return raw ? (JSON.parse(raw) as string[]) : [];
    } catch {
      return [];
    }
  });
  const [shelfPerfumes, setShelfPerfumes] = useState<Record<string, Perfume>>({});
  const [shelfRecs, setShelfRecs] = useState<SimilarMatch[]>([]);
  const [loadingRecs, setLoadingRecs] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getFilters()
      .then(setFilters)
      .catch(() => setError('Não foi possível conectar na API FastAPI em http://127.0.0.1:8000'));
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setLoadingList(true);
      searchPerfumes({
        q: query || undefined,
        family: selectedFamily || undefined,
        season: selectedSeason || undefined,
        time_of_day: selectedTime || undefined,
        only_brazilian: onlyBrazilian || undefined,
        limit: 24,
      })
        .then((res) => {
          setPerfumes(res.items);
          setTotal(res.total);
          setError(null);
          if (!selected && res.items.length > 0) {
            setSelected(res.items[0]);
            setCompareA(res.items[0]);
          }
          if (!compareB && res.items.length > 1) {
            setCompareB(res.items[1]);
          }
          setShelfPerfumes((prev) => {
            const next = { ...prev };
            for (const p of res.items) next[p.id] = p;
            return next;
          });
        })
        .catch(() => setError('Erro ao carregar catálogo. Verifique se o backend está rodando.'))
        .finally(() => setLoadingList(false));
    }, 200);
    return () => clearTimeout(timer);
  }, [query, selectedFamily, selectedSeason, selectedTime, onlyBrazilian]);

  useEffect(() => {
    if (!selected) return;
    setLoadingSimilar(true);
    getSimilarPerfumes(selected.id, 6)
      .then((res) => setSimilar(res.similar))
      .catch(() => setSimilar([]))
      .finally(() => setLoadingSimilar(false));
  }, [selected]);

  useEffect(() => {
    localStorage.setItem(SHELF_STORAGE_KEY, JSON.stringify(shelfIds));
    if (shelfIds.length === 0) {
      setShelfRecs([]);
      return;
    }
    const missing = shelfIds.filter((id) => !shelfPerfumes[id]);
    if (missing.length > 0) {
      getPerfumesBatch(missing)
        .then((res) => {
          setShelfPerfumes((prev) => {
            const next = { ...prev };
            for (const p of res.items) next[p.id] = p;
            return next;
          });
        })
        .catch(() => {});
    }
    setLoadingRecs(true);
    getShelfRecommendations(shelfIds, 8)
      .then((res) => setShelfRecs(res.recommendations))
      .catch(() => setShelfRecs([]))
      .finally(() => setLoadingRecs(false));
  }, [shelfIds]);

  const toggleShelf = (perfume: Perfume) => {
    setShelfPerfumes((prev) => ({ ...prev, [perfume.id]: perfume }));
    setShelfIds((prev) =>
      prev.includes(perfume.id) ? prev.filter((id) => id !== perfume.id) : [...prev, perfume.id]
    );
  };

  const isInShelf = (id: string) => shelfIds.includes(id);

  const openCompareWith = (a: Perfume, b?: Perfume) => {
    setCompareA(a);
    if (b) setCompareB(b);
    else if (similar.length > 0) setCompareB(similar[0].perfume);
    setTab('compare');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="editorial-grid-bg min-h-screen bg-[#0a0908] text-[#f3eee7]">
      {/* Navegação Editorial Minimalista */}
      <header className="sticky top-0 z-30 border-b border-white/10 bg-[#0a0908]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
          <button
            onClick={() => setTab('explore')}
            className="text-left transition hover:opacity-85"
          >
            <p className="font-serif text-2xl font-medium tracking-[0.06em] text-[#f8f3eb]">
              ATELIER <span className="italic text-[#c8a97e]">Olfativo</span>
            </p>
            <p className="text-[10px] uppercase tracking-[0.26em] text-stone-500">
              Perfumaria Interativa 3D • Brasil & Mundo
            </p>
          </button>

          <nav className="flex items-center gap-6">
            {[
              { id: 'explore', label: `Explorar (${total || 2344})` },
              { id: 'compare', label: 'Comparar' },
              { id: 'shelf', label: `Prateleira 3D (${shelfIds.length})` },
            ].map((item) => {
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setTab(item.id as 'explore' | 'compare' | 'shelf')}
                  className={`relative pb-1 text-xs font-medium uppercase tracking-[0.18em] transition ${
                    active ? 'text-[#f8f3eb]' : 'text-stone-400 hover:text-stone-200'
                  }`}
                >
                  {item.label}
                  {active && (
                    <span className="absolute inset-x-0 -bottom-[17px] h-[1.5px] bg-[#c8a97e]" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-8 sm:px-8">
        {error && (
          <div className="mb-6 rounded-2xl border border-red-500/30 bg-red-950/30 px-4 py-3 text-sm text-red-200">
            {error}
          </div>
        )}

        {tab === 'explore' && (
          <div className="space-y-12">
            {/* Palco Editorial 3D + Ficha Olfativa */}
            {selected && (
              <section className="grid grid-cols-1 gap-8 lg:grid-cols-12">
                {/* Frasco 3D com Borrifada */}
                <div className="lg:col-span-5">
                  <div className="mb-2.5 flex items-center justify-between">
                    <span className="text-[10px] uppercase tracking-[0.24em] text-stone-400">
                      Estúdio 3D • Interação Real
                    </span>
                    <button
                      onClick={() => setAutoRotate((r) => !r)}
                      className="flex items-center gap-1.5 text-[11px] uppercase tracking-[0.15em] text-stone-400 transition hover:text-[#c8a97e]"
                    >
                      <RotateCw className={`h-3 w-3 ${autoRotate ? 'animate-spin' : ''}`} />
                      {autoRotate ? 'Rotação ativa' : 'Rotação pausada'}
                    </button>
                  </div>
                  <PerfumeBottle3D perfume={selected} autoRotate={autoRotate} />
                </div>

                {/* Ficha Editorial do Perfume */}
                <div className="flex flex-col justify-between rounded-3xl border border-white/10 bg-[#110f0d]/90 p-7 lg:col-span-7">
                  <div className="space-y-6">
                    <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
                      <div>
                        <p className="text-[11px] font-medium uppercase tracking-[0.24em] text-[#c8a97e]">
                          {selected.house} • {selected.concentration_label}
                        </p>
                        <h2 className="mt-1.5 font-serif text-4xl font-medium tracking-tight text-[#fbf7f0] sm:text-5xl">
                          {selected.name}
                        </h2>

                        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                          {selected.is_brazilian && (
                            <span className="rounded-full border border-emerald-500/35 bg-emerald-500/10 px-3 py-0.5 text-emerald-300">
                              🇧🇷 Perfumaria Nacional
                            </span>
                          )}
                          <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-0.5 text-stone-200">
                            {selected.family_pt}
                          </span>
                          {selected.gender_pt && (
                            <span className="rounded-full border border-white/10 px-3 py-0.5 text-stone-300">
                              {selected.gender_pt}
                            </span>
                          )}
                          {selected.year && (
                            <span className="text-stone-500">• {selected.year}</span>
                          )}
                        </div>
                      </div>

                      {/* Bloco de Preço Médio Estimado */}
                      <div className="rounded-2xl border border-[#c8a97e]/25 bg-[#171410] px-4 py-3 text-right">
                        <p className="text-[10px] uppercase tracking-[0.2em] text-stone-400">
                          Média Estimada
                        </p>
                        <p className="mt-0.5 font-serif text-3xl font-semibold text-[#f3e2c4]">
                          {formatBRL(selected.price_avg_brl)}
                        </p>
                        <p className="text-[11px] text-stone-400">
                          {formatBRL(selected.price_min_brl)} a {formatBRL(selected.price_max_brl)}
                        </p>
                      </div>
                    </div>

                    {/* Descrição Natural em Português */}
                    <p className="text-sm leading-relaxed text-stone-300">{selected.description}</p>

                    {/* Acordes / Sensação */}
                    <div className="space-y-2.5">
                      <p className="text-[10px] uppercase tracking-[0.24em] text-stone-400">
                        Assinatura Olfativa
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {selected.character_pt.map((ch) => (
                          <span
                            key={ch}
                            className="rounded-full border border-[#c8a97e]/25 bg-[#c8a97e]/10 px-3 py-1 text-xs font-medium text-[#e9d3af]"
                          >
                            {ch}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Pirâmide / Notas em Português */}
                    <div className="space-y-3">
                      <p className="text-[10px] uppercase tracking-[0.24em] text-stone-400">
                        {selected.has_pyramid
                          ? 'Evolução na Pele (Pirâmide Olfativa)'
                          : 'Notas Principais'}
                      </p>

                      {selected.has_pyramid ? (
                        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                          <div className="rounded-2xl border border-white/10 bg-black/30 p-3.5">
                            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#c8a97e]">
                              01 · Saída
                            </p>
                            <p className="mt-1.5 text-xs leading-relaxed text-stone-300">
                              {(selected.top_notes_pt ?? selected.top_notes).join(', ') || '—'}
                            </p>
                          </div>
                          <div className="rounded-2xl border border-white/10 bg-black/30 p-3.5">
                            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#c8a97e]">
                              02 · Coração
                            </p>
                            <p className="mt-1.5 text-xs leading-relaxed text-stone-300">
                              {(selected.heart_notes_pt ?? selected.heart_notes).join(', ') || '—'}
                            </p>
                          </div>
                          <div className="rounded-2xl border border-white/10 bg-black/30 p-3.5">
                            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#c8a97e]">
                              03 · Fundo
                            </p>
                            <p className="mt-1.5 text-xs leading-relaxed text-stone-300">
                              {(selected.base_notes_pt ?? selected.base_notes).join(', ') || '—'}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <div className="flex flex-wrap gap-1.5">
                          {(selected.notes_pt ?? selected.notes).map((n) => (
                            <span
                              key={n}
                              className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-stone-200"
                            >
                              {n}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Rodapé da Ficha: Ocasião + Botões de Ação */}
                  <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-white/10 pt-5">
                    <div className="flex flex-wrap items-center gap-4 text-xs text-stone-400">
                      <span>Estações: {selected.seasons_pt.join(', ') || 'Versátil'}</span>
                      <span>•</span>
                      <span>Uso: {selected.times_of_day_pt.join(', ') || 'Qualquer hora'}</span>
                    </div>

                    <div className="flex items-center gap-2.5">
                      <button
                        onClick={() => openCompareWith(selected)}
                        className="flex items-center gap-1.5 rounded-full border border-white/15 px-4 py-2 text-xs font-medium text-stone-200 transition hover:border-[#c8a97e] hover:text-[#c8a97e]"
                      >
                        <ArrowLeftRight className="h-3.5 w-3.5" />
                        Comparar
                      </button>

                      <button
                        onClick={() => toggleShelf(selected)}
                        className={`flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold transition ${
                          isInShelf(selected.id)
                            ? 'bg-[#c8a97e] text-black hover:brightness-110'
                            : 'border border-[#c8a97e]/50 bg-[#c8a97e]/15 text-[#f2dfbe] hover:bg-[#c8a97e]/25'
                        }`}
                      >
                        {isInShelf(selected.id) ? (
                          <>
                            <BookmarkCheck className="h-3.5 w-3.5" />
                            Na Prateleira 3D
                          </>
                        ) : (
                          <>
                            <Bookmark className="h-3.5 w-3.5" />
                            Salvar na Prateleira
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              </section>
            )}

            {/* Laços Olfativos — Perfumes Parecidos */}
            {selected && (
              <section className="space-y-4">
                <div className="flex flex-wrap items-end justify-between gap-2">
                  <div>
                    <p className="text-[10px] uppercase tracking-[0.24em] text-[#c8a97e]">
                      Conexões Olfativas
                    </p>
                    <h3 className="font-serif text-3xl font-medium text-[#f8f3eb]">
                      Parecidos com {selected.name}
                    </h3>
                  </div>
                  <p className="text-xs text-stone-500">
                    Clique para abrir no Estúdio 3D ou compare diretamente
                  </p>
                </div>

                {loadingSimilar ? (
                  <p className="text-sm text-stone-400">Mapeando laços olfativos...</p>
                ) : (
                  <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
                    {similar.map((item) => (
                      <div
                        key={item.perfume.id}
                        onClick={() => {
                          setSelected(item.perfume);
                          window.scrollTo({ top: 0, behavior: 'smooth' });
                        }}
                        className="group flex cursor-pointer flex-col justify-between rounded-2xl border border-white/10 bg-[#12100e] p-4 transition hover:border-[#c8a97e]/50 hover:bg-[#171411]"
                      >
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-center gap-3 min-w-0">
                              <PerfumeThumb perfume={item.perfume} size="sm" />
                              <div className="min-w-0">
                                <p className="truncate font-serif text-lg font-medium text-[#f8f3eb] group-hover:text-[#e5ca9d]">
                                  {item.perfume.name}
                                </p>
                                <p className="truncate text-xs text-stone-400">
                                  {item.perfume.house} {item.perfume.is_brazilian ? '• 🇧🇷' : ''}
                                </p>
                              </div>
                            </div>
                            <span className="shrink-0 rounded-full border border-[#c8a97e]/35 bg-[#c8a97e]/10 px-2.5 py-0.5 text-xs font-semibold text-[#e5ca9d]">
                              {item.similarity}%
                            </span>
                          </div>
                          <p className="mt-3 text-xs leading-relaxed text-stone-400">
                            {item.reason}
                          </p>
                        </div>

                        <div className="mt-3.5 flex items-center justify-between border-t border-white/5 pt-2.5 text-xs">
                          <span className="text-stone-300">
                            ~{formatBRL(item.perfume.price_avg_brl)}
                          </span>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              openCompareWith(selected, item.perfume);
                            }}
                            className="flex items-center gap-1 text-[11px] uppercase tracking-wider text-[#c8a97e] hover:underline"
                          >
                            <ArrowLeftRight className="h-3 w-3" />
                            Comparar
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}

            {/* Catálogo + Filtros (incluindo Uso: Dia / Fim de tarde / Noite) */}
            <section className="space-y-5 border-t border-white/10 pt-8">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.24em] text-[#c8a97e]">
                    Acervo Completo
                  </p>
                  <h3 className="font-serif text-3xl font-medium text-[#f8f3eb]">
                    Explorar Fragrâncias
                  </h3>
                </div>

                {/* Filtro rápido de Período de Uso (Dia / Fim de tarde / Noite) */}
                <div className="flex flex-wrap items-center gap-1.5 rounded-full border border-white/10 bg-[#12100e] p-1">
                  {[
                    { value: '', label: 'Todos os horários', icon: null },
                    { value: 'Dia', label: 'Dia', icon: Sun },
                    { value: 'Fim de tarde', label: 'Fim de tarde', icon: Sunset },
                    { value: 'Noite', label: 'Noite', icon: Moon },
                  ].map((opt) => {
                    const Icon = opt.icon;
                    const active = selectedTime === opt.value;
                    return (
                      <button
                        key={opt.label}
                        onClick={() => setSelectedTime(opt.value)}
                        className={`flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                          active
                            ? 'bg-[#c8a97e] text-black'
                            : 'text-stone-400 hover:text-stone-100'
                        }`}
                      >
                        {Icon && <Icon className="h-3.5 w-3.5" />}
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="flex flex-col gap-3 md:flex-row">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-500" />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Buscar por perfume (Malbec, Kaiak, Libre), marca (Boticário, Natura) ou nota (Baunilha)..."
                    className="w-full rounded-full border border-white/10 bg-[#12100e] py-2.5 pl-11 pr-4 text-sm text-[#f3eee7] placeholder-stone-500 focus:border-[#c8a97e]/60 focus:outline-none"
                  />
                </div>

                <button
                  onClick={() => setOnlyBrazilian((v) => !v)}
                  className={`flex items-center justify-center gap-2 rounded-full border px-5 py-2.5 text-xs font-semibold uppercase tracking-wider transition ${
                    onlyBrazilian
                      ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-300'
                      : 'border-white/10 bg-[#12100e] text-stone-300 hover:border-white/25'
                  }`}
                >
                  🇧🇷 Só Nacionais
                </button>

                <select
                  value={selectedFamily}
                  onChange={(e) => setSelectedFamily(e.target.value)}
                  className="rounded-full border border-white/10 bg-[#12100e] px-4 py-2.5 text-xs text-stone-200 focus:border-[#c8a97e]/60 focus:outline-none"
                >
                  <option value="">Todas as famílias</option>
                  {filters?.families.map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))}
                </select>

                <select
                  value={selectedSeason}
                  onChange={(e) => setSelectedSeason(e.target.value)}
                  className="rounded-full border border-white/10 bg-[#12100e] px-4 py-2.5 text-xs text-stone-200 focus:border-[#c8a97e]/60 focus:outline-none"
                >
                  <option value="">Todas as estações</option>
                  {filters?.seasons.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center justify-between text-xs text-stone-500">
                <span>
                  Exibindo {perfumes.length} de {total} fragrâncias
                </span>
                {(query || selectedFamily || selectedSeason || selectedTime || onlyBrazilian) && (
                  <button
                    onClick={() => {
                      setQuery('');
                      setSelectedFamily('');
                      setSelectedSeason('');
                      setSelectedTime('');
                      setOnlyBrazilian(false);
                    }}
                    className="text-[#c8a97e] hover:underline"
                  >
                    Limpar filtros
                  </button>
                )}
              </div>

              {loadingList ? (
                <p className="py-12 text-center text-sm text-stone-400">Carregando acervo...</p>
              ) : (
                <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
                  {perfumes.map((p) => {
                    const active = selected?.id === p.id;
                    return (
                      <div
                        key={p.id}
                        onClick={() => {
                          setSelected(p);
                          window.scrollTo({ top: 0, behavior: 'smooth' });
                        }}
                        className={`group cursor-pointer rounded-2xl border p-4 transition ${
                          active
                            ? 'border-[#c8a97e]/70 bg-[#1a1611]'
                            : 'border-white/10 bg-[#110f0d] hover:border-white/25 hover:bg-[#161310]'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-3 min-w-0">
                            <PerfumeThumb perfume={p} size="md" />
                            <div className="min-w-0">
                              <p className="truncate font-serif text-lg font-medium text-[#f8f3eb] group-hover:text-[#e5ca9d]">
                                {p.name}
                              </p>
                              <p className="truncate text-xs text-stone-400">{p.house}</p>
                            </div>
                          </div>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleShelf(p);
                            }}
                            title="Salvar na prateleira 3D"
                            className="rounded-full p-1.5 text-stone-500 transition hover:bg-white/5 hover:text-[#c8a97e]"
                          >
                            {isInShelf(p.id) ? (
                              <BookmarkCheck className="h-4 w-4 text-[#c8a97e]" />
                            ) : (
                              <Bookmark className="h-4 w-4" />
                            )}
                          </button>
                        </div>

                        <div className="mt-3 flex flex-wrap items-center gap-1.5">
                          {p.is_brazilian && (
                            <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-medium text-emerald-300">
                              🇧🇷 BR
                            </span>
                          )}
                          <span className="rounded-full border border-white/10 px-2 py-0.5 text-[10px] text-stone-300">
                            {p.family_pt}
                          </span>
                          <span className="ml-auto text-xs font-medium text-[#c8a97e]">
                            ~{formatBRL(p.price_avg_brl)}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </div>
        )}

        {tab === 'compare' && (
          <CompareView
            initialA={compareA}
            initialB={compareB}
            onInspectPerfume={(p) => {
              setSelected(p);
              setTab('explore');
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
          />
        )}

        {tab === 'shelf' && (
          <div className="space-y-8">
            <section className="space-y-4">
              <div>
                <p className="text-[10px] uppercase tracking-[0.24em] text-[#c8a97e]">
                  Sua Coleção Pessoal
                </p>
                <h2 className="font-serif text-4xl font-medium text-[#f8f3eb]">
                  Minha Prateleira 3D
                </h2>
                <p className="mt-1 text-sm text-stone-400">
                  Estante planejada com painel ripado e iluminação LED — gire o ambiente e clique
                  nos frascos para abrir no Estúdio 3D.
                </p>
              </div>

              <Shelf3D
                perfumes={shelfIds
                  .map((id) => shelfPerfumes[id])
                  .filter((p): p is Perfume => Boolean(p))}
                onSelectPerfume={(p) => {
                  setSelected(p);
                  setTab('explore');
                }}
              />

              {shelfIds.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-white/15 p-8 text-center">
                  <p className="text-sm text-stone-400">
                    Sua prateleira ainda está vazia. Volte em <strong>Explorar</strong> e salve os
                    perfumes que você possui ou gosta para vê-los aqui em 3D.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {shelfIds.map((id) => {
                    const p = shelfPerfumes[id];
                    return (
                      <div
                        key={id}
                        className="flex items-center justify-between rounded-2xl border border-white/10 bg-[#12100e] p-3.5"
                      >
                        <button
                          onClick={() => {
                            if (p) {
                              setSelected(p);
                              setTab('explore');
                            }
                          }}
                          className="flex min-w-0 items-center gap-2.5 text-left"
                        >
                          {p && (
                            <span
                              className="h-8 w-8 shrink-0 rounded-lg border border-white/10"
                              style={{ backgroundColor: p.visual.liquid }}
                            />
                          )}
                          <div className="min-w-0">
                            <p className="truncate font-serif text-base font-medium text-white hover:text-[#c8a97e]">
                              {p?.name ?? id}
                            </p>
                            <p className="truncate text-xs text-stone-400">
                              {p?.house ?? ''} • ~{formatBRL(p?.price_avg_brl)}
                            </p>
                          </div>
                        </button>
                        <button
                          onClick={() => setShelfIds((prev) => prev.filter((x) => x !== id))}
                          className="ml-2 text-xs text-rose-400 hover:underline"
                        >
                          Remover
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            {shelfIds.length > 0 && (
              <section className="space-y-4 border-t border-white/10 pt-6">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.24em] text-[#c8a97e]">
                    Curadoria Inteligente
                  </p>
                  <h3 className="font-serif text-3xl font-medium text-[#f8f3eb]">
                    Recomendados para o seu perfil
                  </h3>
                </div>
                {loadingRecs ? (
                  <p className="text-sm text-stone-400">Calculando recomendações...</p>
                ) : (
                  <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
                    {shelfRecs.map((rec) => (
                      <button
                        key={rec.perfume.id}
                        onClick={() => {
                          setSelected(rec.perfume);
                          setTab('explore');
                        }}
                        className="flex flex-col justify-between rounded-2xl border border-white/10 bg-[#12100e] p-4 text-left transition hover:border-[#c8a97e]/50"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <span
                              className="h-7 w-7 rounded-lg border border-white/10"
                              style={{ backgroundColor: rec.perfume.visual.liquid }}
                            />
                            <span className="rounded-full border border-[#c8a97e]/30 bg-[#c8a97e]/10 px-2.5 py-0.5 text-xs font-semibold text-[#e5ca9d]">
                              {rec.similarity}%
                            </span>
                          </div>
                          <p className="mt-2.5 font-serif text-lg font-medium text-[#f8f3eb]">
                            {rec.perfume.name}
                          </p>
                          <p className="text-xs text-stone-400">
                            {rec.perfume.house} • ~{formatBRL(rec.perfume.price_avg_brl)}
                          </p>
                        </div>
                        <div className="mt-3 space-y-1 text-xs text-stone-400">
                          {rec.closest_in_shelf && (
                            <p className="text-[#c8a97e]">
                              Puxado por: {rec.closest_in_shelf.name}
                            </p>
                          )}
                          <p>{rec.reason}</p>
                        </div>
                      </button>
                    ))}
                  </div>
                )}
              </section>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
