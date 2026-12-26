import { useEffect, useState } from 'react';
import {
  Bookmark,
  BookmarkCheck,
  Compass,
  Droplets,
  Flame,
  RotateCw,
  Search,
  Sparkles,
  Sun,
  Tag,
} from 'lucide-react';
import {
  getFilters,
  getPerfumesBatch,
  getShelfRecommendations,
  getSimilarPerfumes,
  searchPerfumes,
} from './api';
import { PerfumeBottle3D } from './components/PerfumeBottle3D';
import { Shelf3D } from './components/Shelf3D';
import type { FiltersResponse, Perfume, SimilarMatch } from './types';

const SHELF_STORAGE_KEY = 'projeto-perfume:shelf-v1';

export default function App() {
  const [tab, setTab] = useState<'explore' | 'shelf'>('explore');
  const [filters, setFilters] = useState<FiltersResponse | null>(null);
  const [query, setQuery] = useState('');
  const [selectedFamily, setSelectedFamily] = useState('');
  const [selectedSeason, setSelectedSeason] = useState('');
  const [onlyBrazilian, setOnlyBrazilian] = useState(false);

  const [perfumes, setPerfumes] = useState<Perfume[]>([]);
  const [total, setTotal] = useState(0);
  const [loadingList, setLoadingList] = useState(true);

  const [selected, setSelected] = useState<Perfume | null>(null);
  const [similar, setSimilar] = useState<SimilarMatch[]>([]);
  const [loadingSimilar, setLoadingSimilar] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);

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
        only_brazilian: onlyBrazilian || undefined,
        limit: 24,
      })
        .then((res) => {
          setPerfumes(res.items);
          setTotal(res.total);
          setError(null);
          if (!selected && res.items.length > 0) {
            setSelected(res.items[0]);
          }
          setShelfPerfumes((prev) => {
            const next = { ...prev };
            for (const p of res.items) next[p.id] = p;
            return next;
          });
        })
        .catch(() => setError('Erro ao carregar catálogo. Verifique se o backend está rodando.'))
        .finally(() => setLoadingList(false));
    }, 220);
    return () => clearTimeout(timer);
  }, [query, selectedFamily, selectedSeason, onlyBrazilian]);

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
    // Garantir que todos os perfumes salvos na prateleira tenham dados completos (mesmo após F5)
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

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-zinc-800/80 bg-zinc-950/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-amber-700 text-zinc-950 shadow-lg shadow-amber-500/20">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-zinc-50">
                Projeto Perfume
              </h1>
              <p className="text-xs text-zinc-400">
                Tradutor Olfativo • Conexões • Estúdio 3D
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-2">
            <button
              onClick={() => setTab('explore')}
              className={`flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-medium transition ${
                tab === 'explore'
                  ? 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/40'
                  : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
              }`}
            >
              <Compass className="h-4 w-4" />
              Explorar ({total || 1479})
            </button>
            <button
              onClick={() => setTab('shelf')}
              className={`flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-medium transition ${
                tab === 'shelf'
                  ? 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/40'
                  : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
              }`}
            >
              <Bookmark className="h-4 w-4" />
              Minha Prateleira ({shelfIds.length})
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {error && (
          <div className="mb-6 rounded-xl border border-red-500/30 bg-red-950/40 px-4 py-3 text-sm text-red-200">
            {error}
          </div>
        )}

        {tab === 'explore' ? (
          <div className="space-y-8">
            {/* Estúdio 3D + Tradutor Olfativo do Perfume Selecionado */}
            {selected && (
              <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                {/* Coluna 3D */}
                <div className="lg:col-span-5">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                      Visualizador 3D Interativo
                    </span>
                    <button
                      onClick={() => setAutoRotate((r) => !r)}
                      className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-xs transition ${
                        autoRotate
                          ? 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30'
                          : 'bg-zinc-900 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <RotateCw className={`h-3.5 w-3.5 ${autoRotate ? 'animate-spin' : ''}`} />
                      {autoRotate ? 'Girando' : 'Pausado'}
                    </button>
                  </div>
                  <PerfumeBottle3D perfume={selected} autoRotate={autoRotate} />
                </div>

                {/* Coluna Tradutor de Cheiro */}
                <div className="flex flex-col justify-between rounded-2xl border border-zinc-800 bg-zinc-900/50 p-6 lg:col-span-7">
                  <div className="space-y-5">
                    <div className="flex flex-wrap items-start justify-between gap-4">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-widest text-amber-400">
                          {selected.house} • {selected.concentration_label}
                        </p>
                        <h2 className="mt-1 text-3xl font-bold tracking-tight text-white">
                          {selected.name}
                        </h2>
                        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                          {selected.is_brazilian && (
                            <span className="rounded-full bg-emerald-500/15 px-3 py-1 font-semibold text-emerald-300 ring-1 ring-emerald-500/30">
                              🇧🇷 Nacional
                            </span>
                          )}
                          <span className="rounded-full bg-zinc-800 px-3 py-1 font-medium text-zinc-200">
                            {selected.family_pt}
                          </span>
                          {selected.secondary_family_pt && (
                            <span className="rounded-full bg-zinc-800/70 px-3 py-1 text-zinc-300">
                              + {selected.secondary_family_pt}
                            </span>
                          )}
                          {selected.gender_pt && (
                            <span className="rounded-full bg-zinc-800/70 px-3 py-1 text-zinc-300">
                              {selected.gender_pt}
                            </span>
                          )}
                          {selected.year && (
                            <span className="rounded-full bg-zinc-800/70 px-3 py-1 text-zinc-400">
                              {selected.year}
                            </span>
                          )}
                        </div>
                      </div>

                      <button
                        onClick={() => toggleShelf(selected)}
                        className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition ${
                          isInShelf(selected.id)
                            ? 'bg-amber-500 text-zinc-950 hover:bg-amber-400'
                            : 'border border-zinc-700 bg-zinc-900 text-zinc-100 hover:border-amber-500/60 hover:text-amber-300'
                        }`}
                      >
                        {isInShelf(selected.id) ? (
                          <>
                            <BookmarkCheck className="h-4 w-4" />
                            Na minha prateleira
                          </>
                        ) : (
                          <>
                            <Bookmark className="h-4 w-4" />
                            Salvar na prateleira
                          </>
                        )}
                      </button>
                    </div>

                    {selected.description && (
                      <p className="text-sm leading-relaxed text-zinc-300">
                        {selected.description}
                      </p>
                    )}

                    {/* Perfil / Acordes */}
                    <div>
                      <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                        <Flame className="h-3.5 w-3.5 text-amber-400" />
                        Sensação do Cheiro (Acordes)
                      </h3>
                      <div className="flex flex-wrap gap-2">
                        {selected.character_pt.map((ch) => (
                          <span
                            key={ch}
                            className="rounded-lg border border-amber-500/20 bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-200"
                          >
                            {ch}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Pirâmide Olfativa */}
                    <div>
                      <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                        <Droplets className="h-3.5 w-3.5 text-sky-400" />
                        {selected.has_pyramid
                          ? 'Pirâmide Olfativa (como evolui na pele)'
                          : 'Notas Principais'}
                      </h3>

                      {selected.has_pyramid ? (
                        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                          <div className="rounded-xl border border-zinc-800 bg-zinc-950/60 p-3">
                            <p className="text-[11px] font-semibold uppercase text-emerald-400">
                              1. Topo (primeiros min)
                            </p>
                            <p className="mt-1 text-xs leading-relaxed text-zinc-300">
                              {(selected.top_notes_pt ?? selected.top_notes).join(', ') || '—'}
                            </p>
                          </div>
                          <div className="rounded-xl border border-zinc-800 bg-zinc-950/60 p-3">
                            <p className="text-[11px] font-semibold uppercase text-amber-400">
                              2. Coração (corpo)
                            </p>
                            <p className="mt-1 text-xs leading-relaxed text-zinc-300">
                              {(selected.heart_notes_pt ?? selected.heart_notes).join(', ') || '—'}
                            </p>
                          </div>
                          <div className="rounded-xl border border-zinc-800 bg-zinc-950/60 p-3">
                            <p className="text-[11px] font-semibold uppercase text-rose-400">
                              3. Fundo (fixação)
                            </p>
                            <p className="mt-1 text-xs leading-relaxed text-zinc-300">
                              {(selected.base_notes_pt ?? selected.base_notes).join(', ') || '—'}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <div className="flex flex-wrap gap-1.5">
                          {(selected.notes_pt ?? selected.notes).map((n) => (
                            <span
                              key={n}
                              className="rounded-md bg-zinc-800 px-2.5 py-1 text-xs text-zinc-200"
                            >
                              {n}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Ocasião / Estações */}
                  <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-zinc-800 pt-4 text-xs text-zinc-400">
                    <div className="flex items-center gap-2">
                      <Sun className="h-4 w-4 text-amber-400" />
                      <span>Estações: {selected.seasons_pt.join(', ') || 'Versátil'}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Tag className="h-4 w-4 text-zinc-500" />
                      <span>Uso: {selected.times_of_day_pt.join(', ') || 'Qualquer hora'}</span>
                    </div>
                  </div>
                </div>
              </section>
            )}

            {/* Perfumes Parecidos (Laços Olfativos) */}
            {selected && (
              <section className="space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-lg font-semibold text-white">
                      Laços Olfativos — Parecidos com {selected.name}
                    </h3>
                    <p className="text-xs text-zinc-400">
                      Clique em qualquer perfume parecido para explorar e ver o frasco 3D dele
                    </p>
                  </div>
                </div>

                {loadingSimilar ? (
                  <p className="text-sm text-zinc-400">Calculando similaridade...</p>
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {similar.map((item) => (
                      <button
                        key={item.perfume.id}
                        onClick={() => {
                          setSelected(item.perfume);
                          window.scrollTo({ top: 0, behavior: 'smooth' });
                        }}
                        className="group flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 text-left transition hover:border-amber-500/50 hover:bg-zinc-900"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-2.5">
                            <span
                              className="h-8 w-8 shrink-0 rounded-lg border border-white/10 shadow-inner"
                              style={{ backgroundColor: item.perfume.visual.liquid }}
                            />
                            <div>
                              <p className="text-sm font-semibold text-zinc-100 group-hover:text-amber-300">
                                {item.perfume.name}
                              </p>
                              <p className="text-xs text-zinc-400">{item.perfume.house}</p>
                            </div>
                          </div>
                          <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-bold text-emerald-300 ring-1 ring-emerald-500/30">
                            {item.similarity}%
                          </span>
                        </div>
                        <p className="mt-3 text-xs leading-relaxed text-zinc-400">{item.reason}</p>
                      </button>
                    ))}
                  </div>
                )}
              </section>
            )}

            {/* Barra de Busca e Filtros do Catálogo */}
            <section className="space-y-4 border-t border-zinc-800/80 pt-6">
              <div className="flex flex-col gap-3 md:flex-row">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Buscar por perfume (ex: Malbec, Kaiak, Libre), marca (Boticário, Natura) ou nota..."
                    className="w-full rounded-xl border border-zinc-800 bg-zinc-900 py-2.5 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 focus:border-amber-500/60 focus:outline-none"
                  />
                </div>

                <button
                  onClick={() => setOnlyBrazilian((v) => !v)}
                  className={`flex items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-medium transition ${
                    onlyBrazilian
                      ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-300'
                      : 'border-zinc-800 bg-zinc-900 text-zinc-300 hover:border-zinc-700'
                  }`}
                >
                  🇧🇷 Só Nacionais
                </button>

                <select
                  value={selectedFamily}
                  onChange={(e) => setSelectedFamily(e.target.value)}
                  className="rounded-xl border border-zinc-800 bg-zinc-900 px-3.5 py-2.5 text-sm text-zinc-200 focus:border-amber-500/60 focus:outline-none"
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
                  className="rounded-xl border border-zinc-800 bg-zinc-900 px-3.5 py-2.5 text-sm text-zinc-200 focus:border-amber-500/60 focus:outline-none"
                >
                  <option value="">Todas as estações</option>
                  {filters?.seasons.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center justify-between text-xs text-zinc-400">
                <span>
                  Mostrando {perfumes.length} de {total} perfumes encontrados
                </span>
                {(query || selectedFamily || selectedSeason || onlyBrazilian) && (
                  <button
                    onClick={() => {
                      setQuery('');
                      setSelectedFamily('');
                      setSelectedSeason('');
                      setOnlyBrazilian(false);
                    }}
                    className="text-amber-400 hover:underline"
                  >
                    Limpar filtros
                  </button>
                )}
              </div>

              {loadingList ? (
                <p className="py-10 text-center text-sm text-zinc-400">Carregando catálogo...</p>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {perfumes.map((p) => {
                    const active = selected?.id === p.id;
                    return (
                      <div
                        key={p.id}
                        onClick={() => {
                          setSelected(p);
                          window.scrollTo({ top: 0, behavior: 'smooth' });
                        }}
                        className={`cursor-pointer rounded-xl border p-4 transition ${
                          active
                            ? 'border-amber-500/70 bg-amber-500/10'
                            : 'border-zinc-800 bg-zinc-900/40 hover:border-zinc-700 hover:bg-zinc-900'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-2.5">
                            <span
                              className="h-9 w-9 shrink-0 rounded-lg border border-white/10"
                              style={{ backgroundColor: p.visual.liquid }}
                            />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-semibold text-zinc-100">
                                {p.name}
                              </p>
                              <p className="truncate text-xs text-zinc-400">{p.house}</p>
                            </div>
                          </div>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleShelf(p);
                            }}
                            title="Salvar na prateleira"
                            className="rounded-lg p-1.5 text-zinc-400 hover:bg-zinc-800 hover:text-amber-300"
                          >
                            {isInShelf(p.id) ? (
                              <BookmarkCheck className="h-4 w-4 text-amber-400" />
                            ) : (
                              <Bookmark className="h-4 w-4" />
                            )}
                          </button>
                        </div>

                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {p.is_brazilian && (
                            <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                              🇧🇷 BR
                            </span>
                          )}
                          <span className="rounded bg-zinc-800 px-2 py-0.5 text-[11px] text-zinc-300">
                            {p.family_pt}
                          </span>
                          {p.character_pt.slice(0, 2).map((c) => (
                            <span
                              key={c}
                              className="rounded bg-zinc-950 px-2 py-0.5 text-[11px] text-zinc-400"
                            >
                              {c}
                            </span>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </div>
        ) : (
          /* Aba Minha Prateleira 3D & Recomendações Personalizadas */
          <div className="space-y-8">
            <section className="space-y-4">
              <div>
                <h2 className="text-2xl font-bold text-white">Minha Prateleira 3D</h2>
                <p className="mt-1 text-sm text-zinc-400">
                  Sua coleção exposta em uma estante planejada com iluminação LED — passe o mouse e
                  clique nos frascos para inspecionar, ou veja recomendações baseadas no seu gosto.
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
                <div className="rounded-2xl border border-dashed border-zinc-800 p-8 text-center">
                  <p className="text-sm text-zinc-400">
                    Sua prateleira ainda está vazia. Volte em <strong>Explorar</strong> e clique em{' '}
                    <strong>Salvar na prateleira</strong> nos perfumes que você tem ou gosta para
                    vê-los aparecer aqui em 3D!
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {shelfIds.map((id) => {
                    const p = shelfPerfumes[id];
                    return (
                      <div
                        key={id}
                        className="flex items-center justify-between rounded-xl border border-zinc-800 bg-zinc-900/60 p-3.5"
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
                              className="h-7 w-7 shrink-0 rounded-md border border-white/10"
                              style={{ backgroundColor: p.visual.liquid }}
                            />
                          )}
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold text-white hover:text-amber-300">
                              {p?.name ?? id}
                            </p>
                            <p className="truncate text-xs text-zinc-400">{p?.house ?? ''}</p>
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
              <section className="space-y-3">
                <h3 className="text-lg font-semibold text-white">
                  Recomendados para o seu perfil olfativo
                </h3>
                {loadingRecs ? (
                  <p className="text-sm text-zinc-400">Calculando recomendações...</p>
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {shelfRecs.map((rec) => (
                      <button
                        key={rec.perfume.id}
                        onClick={() => {
                          setSelected(rec.perfume);
                          setTab('explore');
                        }}
                        className="flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 text-left transition hover:border-amber-500/50"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <span
                              className="h-7 w-7 rounded-lg"
                              style={{ backgroundColor: rec.perfume.visual.liquid }}
                            />
                            <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-xs font-bold text-amber-300">
                              {rec.similarity}% match
                            </span>
                          </div>
                          <p className="mt-2 text-sm font-semibold text-zinc-100">
                            {rec.perfume.name}
                          </p>
                          <p className="text-xs text-zinc-400">{rec.perfume.house}</p>
                        </div>
                        <div className="mt-3 space-y-1 text-xs text-zinc-400">
                          {rec.closest_in_shelf && (
                            <p className="text-amber-300/90">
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
