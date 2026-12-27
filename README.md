# caderno-krita

Plugin para o Krita 5.2 que cria e folheia cadernos em um único arquivo `.kra`.

## Instalar ou atualizar
Com o Krita fechado, no PowerShell: `.\instalar.ps1`

## Usar
1. **Novo caderno** na tela inicial (ou em **Ferramentas > Scripts**).
2. Painel lateral: **Configurações > Painéis > Caderno**.
3. Virar: miniaturas e setas do painel inferior **Páginas do caderno**, botões do painel lateral, `Ctrl+Alt+PgUp` e `Ctrl+Alt+PgDown`.
4. Salvar normalmente (`Ctrl+S`); ao reabrir, volta no mesmo par.

Cada par é um grupo de camadas (`cor`, `sketch`, `arte-final`). Não renomeie os grupos `par-NN`.
A sombra da dobra é a camada `sombra da dobra` (não aparece nas capas): desligue antes de exportar uma imagem.
A lista de camadas do Krita mostra só o par atual. Esse filtro e o botão inicial mexem na interface do Krita por fora da API: confira ao atualizar de versão.

## Limites atuais
Sem exportação em PDF ou inclusão de folhas. O desfazer vale para o caderno todo.

## Código
- `plugin/kritacaderno/regras.py`: folhas, pares e medidas (sem Krita)
- `plugin/kritacaderno/caderno.py`: criação e navegação no documento
- `plugin/kritacaderno/interface.py`: painel, janela e atalhos
- Testes: `python -m unittest discover -s tests`
