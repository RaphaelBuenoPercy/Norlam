"""Estilo (CSS) da interface: classes .nl-*."""

CSS = """
<style>
.block-container { padding-top: 2.2rem; max-width: 1250px; }

.nl-hero { display:flex; align-items:center; gap:1.2rem; padding:1.2rem 1.5rem;
  border-radius:18px; border:1px solid rgba(128,128,128,.28);
  background: linear-gradient(135deg, rgba(76,139,245,.20), rgba(128,128,128,.06));
  margin-bottom:1rem; }
.nl-hero .nome { font-size:2rem; font-weight:800; line-height:1.1; }
.nl-hero .meta { margin-top:.5rem; }
.nl-hero .selo { margin-top:.55rem; font-size:1.05rem; }
.nl-avatar { display:inline-flex; align-items:center; justify-content:center; flex:none; border-radius:50%;
  object-fit:cover; border:2px solid rgba(255,255,255,.35); font-weight:800; vertical-align:middle; margin-right:.4rem; }
.nl-hero > .nl-avatar { margin-right:0; border-width:3px; }
.nl-rank .quem { display:inline-flex; align-items:center; gap:.2rem; }
.nl-hall-card .nl-avatar { margin-right:0; border-width:3px; }
.nl-hero .trofeus { margin-top:.5rem; display:flex; flex-wrap:wrap; gap:.35rem; }
.nl-trofeu { display:inline-block; padding:.1rem .6rem; border-radius:999px; font-size:.78rem; font-weight:700;
  color:#f1c40f; background:rgba(241,196,15,.12); border:1px solid rgba(241,196,15,.55); white-space:nowrap; }
.nl-hall { display:grid; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); gap:.8rem; margin:.3rem 0 1.2rem; }
.nl-hall-card { display:flex; gap:.9rem; align-items:center; padding:.8rem 1rem; border-radius:16px;
  background:linear-gradient(135deg, rgba(241,196,15,.16), rgba(128,128,128,.06));
  border:1px solid rgba(241,196,15,.45); }
.nl-hall-card .foto { width:84px; height:84px; border-radius:50%; object-fit:cover; flex:none;
  border:3px solid #f1c40f; }
.nl-hall-card .iniciais { width:84px; height:84px; border-radius:50%; flex:none; display:flex; align-items:center;
  justify-content:center; font-size:1.9rem; font-weight:800; border:3px solid #f1c40f; }
.nl-hall-card .nome { font-size:1.2rem; font-weight:800; line-height:1.15; }
.nl-hall-card .sub { font-size:.8rem; opacity:.75; margin-top:.2rem; }
.nl-hero-mini { padding:.9rem 1.1rem; }
.nl-hero-mini .nome { font-size:1.4rem; }
.nl-nota { margin-left:auto; text-align:center; min-width:110px; }
.nl-nota .valor { font-size:2.6rem; font-weight:800; line-height:1; }
.nl-nota .rotulo { font-size:.7rem; letter-spacing:.08em; opacity:.7; margin-top:.3rem; }

.nl-chip { display:inline-block; padding:.12rem .65rem; margin-right:.4rem;
  border-radius:999px; font-size:.78rem; font-weight:600;
  border:1px solid rgba(128,128,128,.45); }

.nl-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr));
  gap:.7rem; margin:.3rem 0 1.3rem; }
.nl-grid-largo { grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); }
.nl-card { padding:.75rem .95rem; border-radius:14px;
  background:rgba(128,128,128,.10); border:1px solid rgba(128,128,128,.20); }
.nl-card .rotulo { font-size:.74rem; opacity:.75; }
.nl-card .valor { font-size:1.65rem; font-weight:700; line-height:1.25; }
.nl-card .pct { font-size:.8rem; font-weight:600; color:#4C8BF5; margin-top:-.1rem; }
.nl-card .sub { font-size:.72rem; opacity:.6; }

.nl-rk-linha { display:flex; flex-wrap:wrap; gap:.3rem; margin-top:.45rem; }
.nl-rk { font-size:.72rem; padding:.04rem .48rem; border-radius:999px; white-space:nowrap;
  border:1px solid rgba(128,128,128,.35); background:rgba(128,128,128,.12); }
.nl-rk small { opacity:.6; }
.nl-rk.top { border-color:rgba(241,196,15,.7); }
.nl-rk.ouro { background:#f1c40f; border-color:#f1c40f; color:#111; font-weight:700; }
.nl-rk.ouro small { opacity:.75; }

.nl-bar { margin:.15rem 0 1rem; }
.nl-bar .topo { display:flex; justify-content:space-between; font-size:.88rem; margin-bottom:.25rem; }
.nl-bar .trilho { height:9px; border-radius:99px; background:rgba(128,128,128,.22); overflow:hidden; }
.nl-bar .preench { height:100%; border-radius:99px; background:#4C8BF5; }

.nl-rank { padding:.9rem 1rem; border-radius:14px;
  background:rgba(128,128,128,.10); border:1px solid rgba(128,128,128,.20); height:100%; }
.nl-rank .titulo { font-weight:700; margin-bottom:.5rem; }
.nl-rank .linha { display:flex; justify-content:space-between; gap:.6rem;
  padding:.22rem 0; font-size:.92rem; border-bottom:1px solid rgba(128,128,128,.12); }
.nl-rank .linha:last-child { border-bottom:none; }
.nl-dot { display:inline-block; width:.6rem; height:.6rem; border-radius:50%;
  margin-right:.4rem; border:1px solid rgba(255,255,255,.55); }

.nl-vs { width:100%; border-collapse:collapse; text-align:center; font-size:.95rem; }
.nl-vs td { padding:.38rem .4rem; border-bottom:1px solid rgba(128,128,128,.15); }
.nl-vs .rot { opacity:.75; font-size:.82rem; }
.nl-vs .venc { color:#2ecc71; font-weight:800; }
.nl-vs .sec td { font-size:.72rem; letter-spacing:.08em; opacity:.6; padding-top:.8rem; text-align:left; }
.nl-tab { width:100%; border-collapse:collapse; font-size:.93rem; }
.nl-tab th { text-align:center; font-size:.72rem; letter-spacing:.06em; opacity:.65;
  padding:.4rem; border-bottom:2px solid rgba(128,128,128,.35); }
.nl-tab td { text-align:center; padding:.42rem .4rem; border-bottom:1px solid rgba(128,128,128,.15); }
.nl-tab .esq { text-align:left; }
.nl-tab .venc { color:#2ecc71; font-weight:800; }
.nl-tab tr.lider td { background:rgba(241,196,15,.10); }
.nl-vs .head td { font-weight:700; border-bottom:2px solid rgba(128,128,128,.35); }

.nl-jogos { display:grid; grid-template-columns:repeat(auto-fill, minmax(250px, 1fr)); gap:.6rem; margin:.3rem 0 1rem; }
.nl-jogo { border-radius:12px; border:1px solid rgba(128,128,128,.28); background:rgba(128,128,128,.10);
  padding:.5rem .8rem; }
.nl-jogo .linha { display:flex; justify-content:space-between; align-items:center; gap:.6rem; padding:.18rem 0; }
.nl-jogo .gols { font-size:1.15rem; font-weight:600; }
.nl-jogo .vence .gols { color:#2ecc71; font-weight:800; }
.nl-jogo .meta { font-size:.7rem; opacity:.6; margin-top:.15rem; }
.nl-jogo.pendente { opacity:.55; border-style:dashed; text-align:center; padding:1rem .8rem; }
.nl-chave { display:flex; gap:1.1rem; overflow-x:auto; align-items:stretch; margin:.4rem 0 1rem; padding-bottom:.4rem; }
.nl-chave .coluna { flex:1 1 240px; min-width:240px; display:flex; flex-direction:column;
  justify-content:space-around; gap:.7rem; }
.nl-chave .titulo { font-size:.72rem; letter-spacing:.08em; opacity:.65; text-align:center; }

/* tabelas largas rolam para o lado em vez de espremer ou estourar a tela */
.nl-rolagem { overflow-x:auto; -webkit-overflow-scrolling:touch; margin-bottom:.4rem; }
.nl-rolagem .nl-tab { min-width:540px; }

/* celular */
@media (max-width: 640px) {
  .block-container { padding:1rem .8rem 3rem; }
  .nl-hero { flex-direction:column; align-items:flex-start; gap:.6rem; padding:1rem; }
  .nl-hero .nome { font-size:1.55rem; }
  .nl-hero-mini .nome { font-size:1.25rem; }
  .nl-nota { margin-left:0; text-align:left; min-width:0; }
  .nl-nota .valor { font-size:2.2rem; }
  .nl-grid { grid-template-columns:repeat(auto-fill, minmax(135px, 1fr)); }
  .nl-grid-largo, .nl-jogos { grid-template-columns:1fr; }
  .nl-chave .coluna { flex-basis:85%; min-width:230px; }
  .nl-tab, .nl-vs { font-size:.85rem; }
  .nl-card .valor { font-size:1.45rem; }
}
</style>
"""
