# caderno-krita

Plugin para o **Krita** que transforma um único arquivo `.kra` em um caderno de desenho: capa, contracapa,
páginas duplas, virada de folha e imagens de referência ao lado.

**Versão:** 0.1.1 (beta) · **Krita:** 5.2 (testado só na 5.2.14) · **Sistema:** Windows · **Licença:** GPL-3.0

A interface é em português.

## Funcionalidades

### Caderno
- Novo caderno em A4, A5, B5 ou tamanho personalizado, de 2 a 100 folhas, em 200 ou 300 dpi.
- Capa, verso da capa, páginas duplas, verso da contracapa e contracapa em um só arquivo.
- Cada dupla é um grupo com as camadas `cor`, `sketch` e `arte-final`; a lista de camadas mostra só a dupla atual.
- Virada de folha animada, que acompanha zoom, deslocamento, rotação e espelhamento (pode ser desligada).
- Sombra da dobra, que pode ser ligada e desligada.

### Páginas
- Painel inferior com miniaturas e setas; atalhos `Ctrl+Alt+PgUp` e `Ctrl+Alt+PgDown`.
- **+** entre as miniaturas insere 4 páginas; **botão direito > Apagar páginas** remove a dupla clicada e a vizinha.
- `Ctrl+Z` desfaz ou refaz a inserção ou remoção inteira, enquanto o caderno estiver aberto.

### Referências
Painel à direita, dividido em duas partes. As imagens nunca viram camadas.
- **Desta página**: aparecem só na dupla atual e são salvas dentro do `.kra`.
- **Sempre visíveis**: aparecem em todos os cadernos e ficam em `%APPDATA%\krita\caderno-referencias`
  (não vão junto com o `.kra`).
- Adicionar: botão **+**, arrastar do navegador ou do Explorer, ou clicar na metade e usar `Ctrl+V`.
- Clicar ou arrastar a miniatura para fora abre uma janelinha flutuante, redimensionável.
- `Ctrl+clique` na janelinha, ou a ferramenta conta-gotas, pega a cor.
- Botão direito ou `Delete` remove. **Remover não entra no `Ctrl+Z`.**
- Imagens maiores que 2048 px são reduzidas. Se o navegador entregar só o link, o plugin **baixa a imagem da
  internet** (`http`/`https`, até 20 MB).

### Tela inicial
- Botão **Novo caderno**.
- Nos recentes, os cadernos ficam em cima, mostrando só a capa, separados dos desenhos avulsos por uma linha, cada grupo com o seu título.

## Instalar ou atualizar
Há duas formas. Use **uma delas**, com o Krita fechado. O Krita precisa já ter sido aberto ao menos uma vez.

### Instalador (mais fácil)
1. Baixe o `caderno-krita-X.Y.Z-setup.exe` na [última release](https://github.com/lucas-de-F/caderno-krita/releases/latest).
2. Execute. Não precisa de administrador.
3. Abra o Krita.

O instalador não tem assinatura digital, então o Windows deve mostrar **"O Windows protegeu o computador"**.
Se você confiar no arquivo, clique em **Mais informações > Executar assim mesmo**. Se preferir não, use o
código-fonte.

Para remover: **Configurações do Windows > Aplicativos > Caderno para Krita**. Seus cadernos, capas e
referências são mantidos.

### Código-fonte
1. Baixe o **Source code (zip)** da release, ou clone o repositório, em uma pasta que você **não vá apagar**:
   o Krita carrega o plugin direto dela.
2. No PowerShell, dentro da pasta: `powershell -ExecutionPolicy Bypass -File .\instalar.ps1`
3. Abra o Krita.

O script cria um atalho (junction) em `%APPDATA%\krita\pykrita`, copia os arquivos de ação e ativa o plugin.

Para gerar o instalador a partir do código (requer o [Inno Setup 6](https://jrsoftware.org/isinfo.php)):
`.\instalador\gerar.ps1`

## Usar
1. **Novo caderno** na tela inicial, ou em **Ferramentas > Scripts**.
2. Os painéis ficam em **Configurações > Painéis**: **Caderno**, **Páginas do caderno** e **Referências**.
3. Salve normalmente (`Ctrl+S`); ao reabrir, o caderno volta na mesma dupla.

## Cuidados e limites
- É uma versão beta: **mantenha cópia dos desenhos importantes**.
- O Krita 5.2.14 já caiu algumas vezes ao iniciar na máquina de desenvolvimento. A causa não foi investigada
  e não se sabe se é do plugin.
- Parte da interface (lista de camadas, tela inicial, histórico, conta-gotas) é ajustada por fora da API do
  Krita e pode quebrar em outra versão.
- Não renomeie os grupos `par-NN`.
- Desligue a camada `sombra da dobra` antes de exportar uma imagem.
- Sem exportação do caderno em PDF.
- Um caderno sem capa guardada aparece em branco nos recentes até ser aberto uma vez.
- Em cadernos muito grandes o histórico do Krita pode descartar operações antigas.

## Versionamento
Segue o [SemVer](https://semver.org/lang/pt-BR/) (`MAIOR.MENOR.CORREÇÃO`). Enquanto for `0.x`, o formato e o
comportamento podem mudar entre versões. Cada versão tem uma tag `vX.Y.Z`; as mudanças estão no
[CHANGELOG](CHANGELOG.md). A versão instalada está em `plugin/kritacaderno/__init__.py`.

## Código
- `regras.py` e `refregras.py`: regras em Python puro, com testes
- `caderno.py`, `navegar.py`, `historico.py`: documento, navegação e desfazer
- `interface.py`, `paginas.py`, `painel_refs.py`, `janelinha.py`: painéis e janelas
- `transicao.py`, `miniatura.py`, `capas.py`, `tela_inicial.py`: animação, miniaturas e tela inicial
- `referencias.py`, `receber.py`: armazenamento e entrada de imagens
- Testes: `python -m unittest discover -s tests`

## Licença
[GPL-3.0](LICENSE).
