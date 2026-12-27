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

## Tela inicial
Nos recentes, os cadernos ficam em cima, mostrando só a capa, e os desenhos avulsos abaixo de uma linha.
A capa é atualizada ao salvar e fica em `%APPDATA%\krita\caderno-capas`. Um caderno que ainda não tem capa
guardada aparece como página em branco até ser aberto uma vez.

## Referências
Painel **Referências** (abre com o caderno; também em **Configurações > Painéis**), à direita, com divisor ajustável.
As imagens nunca viram camadas.
- **Desta página**: só na dupla atual, salvas dentro do `.kra` (salve com `Ctrl+S`).
- **Sempre visíveis**: em todos os cadernos, salvas em `%APPDATA%\krita\caderno-referencias` (não vão junto com o `.kra`).
- Adicionar: **+**, arrastar do navegador ou do Explorer, ou clicar na metade e usar `Ctrl+V`.
- Clicar ou arrastar a miniatura para fora abre uma janelinha, que pode ficar em qualquer lugar da tela.
- Para pegar uma cor da janelinha: `Ctrl+clique`, ou a ferramenta conta-gotas. Vira a cor de frente.
- Botão direito ou `Delete` remove. **Remover não entra no `Ctrl+Z`.**
- Imagens maiores que 2048 px são reduzidas. Se o navegador entregar só o link, o plugin baixa a imagem (`http`/`https`, até 20 MB).

## Inserir e apagar páginas
- **+** entre as miniaturas insere 4 páginas; **botão direito > Apagar páginas** remove a dupla clicada e a vizinha.
- **Ctrl+Z / refazer** desfaz ou refaz a operação inteira, enquanto o caderno estiver aberto. Usa o painel
  **Histórico de desfazimento** do Krita por baixo (não precisa estar visível).
- Em cadernos muito grandes o histórico do Krita pode encher e descartar operações antigas.

## Limites atuais
Sem exportação em PDF. O desfazer vale para o caderno todo.

## Código
- `plugin/kritacaderno/regras.py`: folhas, pares e medidas (sem Krita)
- `plugin/kritacaderno/caderno.py`: criação e navegação no documento
- `plugin/kritacaderno/interface.py`: painel, janela e atalhos
- `plugin/kritacaderno/painel_refs.py` e `janelinha.py`: painel de referências e janelas flutuantes
- `plugin/kritacaderno/referencias.py`, `receber.py` e `refregras.py`: armazenamento, colar/arrastar e regras
- Testes: `python -m unittest discover -s tests`
