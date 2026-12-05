# Torre de Hanói Educacional

## Sobre o Projeto

Este projeto foi desenvolvido como parte da disciplina **Desenvolvimento e Artefato Tecnológico**, ministrada pela professora **Adria**, da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**.

O objetivo é construir uma versão digital da **Torre de Hanói** para ser apresentada em escolas e outras instituições, promovendo a divulgação da **Ciência da Computação** de forma interativa e acessível.

## Objetivos

- Divulgar conceitos da Ciência da Computação para a comunidade.
- Demonstrar o funcionamento de algoritmos e raciocínio lógico.
- Incentivar o interesse pela área de tecnologia e programação.
- Apoiar ações de extensão universitária da UFRRJ.

## Sobre a Torre de Hanói

A Torre de Hanói é um quebra-cabeça matemático composto por três hastes e vários discos de tamanhos diferentes. O objetivo é mover todos os discos de uma haste para outra, seguindo as regras:

1. Apenas um disco pode ser movido por vez.
2. Um disco maior nunca pode ficar sobre um disco menor.
3. Somente o disco do topo de uma haste pode ser movido.

Esse problema é amplamente utilizado para ensinar conceitos de algoritmos, recursão e resolução de problemas.

## Tecnologias Utilizadas

- Linguagem Python
- Git e GitHub

## Equipe

Projeto desenvolvido pelos alunos da disciplina **Desenvolvimento e Artefato Tecnológico** da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**.

## Etapa 2 — melhorias

- Tutorial interativo com dois discos, separado das partidas registradas.
- Interface com destaque de seleção, métricas e mensagens.
- Efeitos de clique e movimento sintetizados em memória, com botão de som.
- Histórico e recordes por dificuldade persistidos em SQLite.
- O banco `dados/resultados.db` é criado automaticamente. Cada vitória normal é registrada com quantidade de discos, movimentos, mínimo ideal, tempo e data UTC. O tutorial não é registrado. A exclusão do histórico exige dois cliques. Não é necessário instalar SQLite separadamente.

Execute `pip install -r requirements.txt` e `python main.py`.

## Etapa 3 — interface e continuidade de partidas

A versão revisada mantém Python, Pygame e o banco SQLite local. A janela lógica de 1120 × 720 utiliza escalonamento do Pygame. O menu permite escolher de 1 a 5 discos, continuar uma partida, consultar recordes e acessar o tutorial e os créditos originais.

### Executar no Windows

No terminal aberto na pasta que contém `main.py`:

```powershell
python -m pip install -r requirements.txt
python main.py
```

No Linux/macOS, use `python3` em vez de `python`. É necessário um ambiente gráfico para abrir a janela.

### Controles e salvamento

- Clique em uma torre não vazia e depois na torre de destino, ou arraste o disco do topo entre as torres. Clique novamente na origem para cancelar.
- No modo livre, `Ctrl+Z` desfaz; `Ctrl+Y` refaz; `Ctrl+S` cria/substitui o checkpoint.
- No modo livre, o histórico lateral pode ser percorrido em blocos de cinco movimentos. Clique em um registro para voltar ou avançar até aquele estado; **Início** retorna ao estado inicial. Um novo movimento após desfazer descarta o trecho futuro da linha do tempo.
- No modo livre, **Salvar ponto** cria um checkpoint manual; **Restaurar ponto** recupera seu estado sem apagar o esforço e o tempo já acumulados.
- Existe um autosave por partida e um checkpoint manual no modo livre. O autosave é atualizado após movimentos, operações de histórico, restauração, a cada dez segundos de jogo, ao voltar ao menu ou fechar normalmente a janela. O cronômetro não inclui o tempo com o jogo fechado ou no menu. Uma nova partida preserva os salvamentos anteriores. Cada partida em andamento pode ser retomada na aba **Em Andamento** de Recordes e Partidas; a conclusão remove somente os salvamentos da partida concluída. Limpar o histórico exclui apenas os resultados concluídos, sem apagar as partidas em andamento ou seus checkpoints.
- O banco permanece em `dados/resultados.db`. Resultados existentes são preservados: a estrutura é ampliada automaticamente, sem apagar registros anteriores. Faça backup do arquivo antes de atualizar se houver dados importantes.
- O tutorial ensina com dois discos, destaca as torres corretas, apresenta uma demonstração automática e explica a recursão. Não registra resultados.

### Pontuação e recordes

Ao concluir a partida, a pontuação é `arredondar(1000 × (2**n − 1) / esforço)`, limitada a 1.000. O esforço é a quantidade de movimentos válidos executados (inclusive refazer); desfazer ou restaurar não reduz esse contador. O número de movimentos atuais do tabuleiro é separado do esforço total. O jogador escolhe o modo antes de iniciar a partida; os recordes são separados por modo e dificuldade. Resultados anteriores à introdução dos modos permanecem no banco de dados, mas não são exibidos nos recordes dos dois modos.

### Arquivos e testes

- `interface/screen.py`: interface, eventos, animações e tutorial.
- `interface/credits.py`: créditos da versão original.
- `logica/session.py`: sessão, histórico, pontuação, cronômetro e serialização.
- `dados/saves.py`: persistência e conclusão atômica da partida.
- `dados/history.py`: resultados, migração do banco e recordes.
- `tutor/auto_solver.py`: algoritmo recursivo para gerar a solução ideal.
- `tests/test_session.py`: testes da sessão e persistência.

```sh
python -m unittest discover -s tests -v
```

A validação automatizada cobre a lógica e SQLite. O ambiente de geração não disponibilizou Pygame; portanto a execução gráfica precisa ser validada em um computador com a dependência instalada. Verifique especialmente o arraste, a escala da janela, fontes, som e navegação entre telas.

## Tema azul colorido

Interface com fundo azul em degradê, discos em cinco cores, torres com identidades distintas e botões de destaque. A lógica de jogo e o banco SQLite permanecem inalterados. A dependência foi atualizada para `pygame-ce`, que mantém o módulo `pygame`.


### Acessibilidade

Marque a caixa **Alto Contraste** ao lado do controle de som (ou pressione F2) para alternar entre o tema azul colorido e o tema azul-escuro de alto contraste. A troca não modifica a partida nem os dados salvos. A preferência dura enquanto o programa estiver aberto.

### Modos de jogo

- **Modo Livre:** para praticar, com histórico interativo, desfazer, refazer e checkpoints.
- **Modo Desafio:** histórico somente para consulta; desfazer, refazer e checkpoints bloqueados na interface e na lógica. Um movimento inverso manual, se válido, conta como um novo movimento.
- Ambos os modos salvam automaticamente e têm pontuação. O modo original permanece ao continuar uma partida. Salvamentos antigos são retomados no modo livre; resultados anteriores permanecem no banco de dados.

### Identificação do aluno

Antes de iniciar uma nova partida, informe o nome do aluno (até 40 caracteres, com acentos). O nome aparece na partida, na tela de conclusão e nas últimas partidas de cada modo. O nome é armazenado junto ao salvamento automático, ao checkpoint e ao resultado final. Registros antigos sem identificação são exibidos como “Sem nome”, sem apagar dados. O banco existente é migrado automaticamente. Para uso escolar, prefira primeiro nome ou apelido, se não houver necessidade de nome completo.

### Data e horário no histórico

As partidas concluídas exibem a data e a hora da conclusão; as partidas em andamento exibem o último salvamento automático, no horário local do computador (`DD/MM/AAAA às HH:MM`). Registros antigos sem data exibem “Data não registrada” até que haja um novo salvamento, quando aplicável. A limpeza do histórico continua preservando as partidas em andamento e seus checkpoints.

### Integridade das partidas concluídas

Ao realizar o último movimento, o resultado é persistido imediatamente. A conclusão registra o identificador único da partida e remove seus salvamentos e checkpoints na mesma transação. Uma partida finalizada não pode ser retomada nem voltar ao histórico de partidas em andamento por meio de um salvamento antigo. O registro mínimo de conclusão (somente o identificador da partida) permanece após limpar os resultados. Ao abrir um banco antigo, os salvamentos cujos identificadores já constam nos resultados concluídos são removidos automaticamente; os salvamentos de outras partidas permanecem intactos. Para jogar novamente, inicia-se uma nova partida com outro identificador. Os testes de regressão estão em `tests/test_completed.py`.
