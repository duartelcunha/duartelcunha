# Estado do projeto

Resumo: Perfil GitHub v12.0 (`DESIGN.md`: hero generativo monocromatico `880x250` com topografia 3D paralaxe + galeria completa de 11 cartoes compactos de estudio `288x88` em Dark e Light, 3 por linha `33%`, com gradiente dessaturado dedicado por projeto, grain `200px`, destaque especular `1px`, glifos vetoriais unificados na grelha `24u`, 2 repositorios publicos ligados + 9 builds privados anonimizados, tabela de stack completa e retrato `assets/avatar.png`).

Estado: pronto para auditoria independente (`@verifier`) e revisao final antes de push.

Ultima atualizacao: 2026-12-14

## Onde esta
- Ramo atual: `main` (tag `v1-pixel-wizards` preserva o perfil anterior)
- Guia de marca permanente: `DESIGN.md`
- Alteracoes locais sem `git push` automatico
- 24 assets SVG animados gerados: `assets/hero-{dark,light}.svg` (`880x250`) + 22 cartoes compactos `assets/card-<id>-{dark,light}.svg` (`288x88`) para `racks`, `simplecad`, `agents`, `writing`, `mobile`, `mapper`, `writing3d`, `copilot`, `ops`, `portfolio`, `harness`
- Avatar pronto para carregar no GitHub: `assets/avatar.png` (`512x512`)
- Preview dual-theme (GitHub Dark + Light): `preview.html`

## Proximo passo
1. Passar auditoria de 4 eixos via `@verifier` (privacidade, determinismo SHA-256, anti-slop, QA visual Dark 1280px, Light 1280px, Mobile 390px).
2. Rever `preview.html` e decidir quando fazer `git commit` e `git push` para `origin/main`.
3. Atualizar perfil GitHub: carregar `assets/avatar.png` e atualizar bio na sidebar.

## Comandos
```powershell
.\.venv\Scripts\python.exe scripts\build.py
.\.venv\Scripts\python.exe scripts\verify_svgs.py
```

## Criterios de conclusao
- `verify_svgs.py` devolve codigo `0` com contraste WCAG AA `>= 4.5:1` sobre o pico do gradiente e superficie base em todos os 11 projetos (Dark + Light), `< 40 KB` por cartao, frame-0 visivel, `prefers-reduced-motion`, allowlist estrita (`Racks`, `SimpleCAD`) e determinismo SHA-256 nos 24 SVGs + `preview.html` + `avatar.png`.
- Zero nomes de repositorios privados, nomes de clientes ou segredos expostos em qualquer ficheiro.
