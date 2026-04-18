# ADR: Inteligencia arquitectónica en Agent SDK server-side, no en Skills

**Fecha**: 2026-04-18
**Status**: Decidido
**Contexto**: `docs/plans/2026-04-18-roadmap-3-olas.md` Ola 3
**Supersedes**: ninguno

## Decisión

El razonamiento de nivel arquitecto (parseo de briefs, generación de
variantes, modificaciones incrementales) vive como **agentic tools en el
orchestrator Python usando Claude Agent SDK**, NO como Claude Code skills.

Las skills quedan reservadas para workflows de desarrollo (escribir planes,
TDD, review) — no para el uso final del arquitecto.

## Opciones consideradas

1. **Claude Code Skills** (`.claude/skills/*.md`)
   - ✅ Trivial de escribir
   - ❌ Sólo funcionan en Claude Code; rompen portabilidad MCP
   - ❌ Consumen contexto del usuario en cada paso del loop
   - ❌ Misma skill debe re-implementarse para el dashboard React

2. **MCP Prompts** (primitiva MCP nativa)
   - ✅ Portable entre clientes
   - ❌ El cliente sigue siendo quien ejecuta el loop → consume contexto
   - ❌ No puede cachear ni observar internamente

3. **Low-level tools + cliente razona**
   - ✅ Simple
   - ❌ El usuario ve N tool calls por operación compleja
   - ❌ No hay way de garantizar consistencia de workflow entre clientes

4. **Agentic tools en orchestrator (Claude Agent SDK)** ← **ELEGIDO**
   - ✅ Portable: cualquier cliente MCP llama 1 tool y obtiene resultado final
   - ✅ Preserva contexto del usuario
   - ✅ Servidor controla modelo (Sonnet para razonar, Haiku para trivial)
   - ✅ Observable, cacheable, rate-limitable
   - ✅ Reusa exactamente las mismas tools low-level que ya tenemos
   - ❌ Requiere Claude API key en el servidor
   - ❌ Cold start más caro (instancia el agent)

## Consecuencias

- **Ola 3 se reconfigura**: en lugar de "variant_generator.py" como código
  determinístico, es un **agent** con system prompt, tools, y RAG.
- **Nueva dependencia** en `orchestrator/pyproject.toml`:
  `anthropic` SDK.
- **Nueva env var requerida**: `ANTHROPIC_API_KEY` (sólo si el usuario
  quiere habilitar agentic tools; low-level siguen funcionando sin ella).
- **Layout de código**:
  ```
  orchestrator/src/djp_mcp/
    tools/         # low-level (ex-architecture_tools.py)
    agents/        # NUEVO — Claude Agent SDK loops
    rag/           # NUEVO — Firecrawl/Qdrant
    memory/        # NUEVO — SQLite session store
  ```

## Skills que SÍ se mantienen (scope: desarrollo del MCP)

- `writing-plans` — cuando Claude planifica un feature nuevo
- `test-driven-development` — para TDD del plugin C#
- `subagent-driven-development` — para delegar a sub-agentes durante
  desarrollo
- `brainstorming`, `verification-before-completion`, `writing-skills`,
  `using-git-worktrees` — todas operacionales

## Implementación mínima para validar la hipótesis

1. `orchestrator/src/djp_mcp/agents/architect_agent.py`
2. System prompt en `agents/prompts/architect_system.md` con conocimiento
   arquitectónico peruano (RNE, clima, tipologías típicas).
3. Tool MCP: `revit_design_house(brief: str, n_variants: int = 1)` que
   instancia el agent y loopea hasta terminar.
4. Smoke: `revit_design_house("casa 90 m² 2 dorm")` → casa completa en
   Revit en < 2 min.
