# Torre de Hanói Educacional

> Pequenos discos, Grandes ideias.

Jogo educacional desenvolvido em Python para estimular o raciocínio lógico, a resolução de problemas e a aprendizagem de conceitos fundamentais da Ciência da Computação.

## Sobre o projeto

O projeto foi desenvolvido pelos alunos da disciplina **Desenvolvimento e Artefato Tecnológico**, ministrada pela professora **Adria Ramos de Lyra**, da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**.

A proposta consiste em uma versão digital da Torre de Hanói destinada a apresentações em escolas e outras instituições, aproximando a comunidade da Ciência da Computação por meio de uma experiência interativa e acessível.

## Objetivos

- Divulgar a Ciência da Computação para a comunidade.
- Desenvolver o raciocínio lógico e o pensamento algorítmico.
- Apresentar conceitos de recursividade e resolução de problemas.
- Incentivar o interesse por tecnologia e programação.
- Apoiar ações de extensão universitária da UFRRJ.

## Como jogar

A Torre de Hanói é um quebra-cabeça matemático composto por três torres e discos de tamanhos diferentes. O objetivo é transferir todos os discos da torre A para a torre C, utilizando a torre B como auxiliar.

As três regras fundamentais são:

1. Mover apenas um disco por vez.
2. Nunca colocar um disco maior sobre um menor.
3. Mover somente o disco que está no topo de uma torre.

O jogador pode selecionar os discos por clique ou arrastá-los com o mouse. Antes de começar, deve informar seu nome, selecionar a quantidade de discos e escolher o modo de jogo.

### Níveis de dificuldade

| Nível | Discos | Mínimo de movimentos |
| --- | ---: | ---: |
| Iniciante | 1 | 1 |
| Tutorial | 2 | 3 |
| Fácil | 3 | 7 |
| Normal | 4 | 15 |
| Difícil | 5 | 31 |

### Modos de jogo

| Recurso | Modo Livre | Modo Desafio |
| --- | --- | --- |
| Histórico de movimentos | Interativo | Somente consulta |
| Desfazer e refazer | Sim | Não |
| Pontos de salvamento manuais | Sim | Não |
| Salvamento automático | Sim | Sim |
| Pontuação e recordes | Sim | Sim |

O **Modo Livre** permite experimentar estratégias e recuperar estados anteriores. O **Modo Desafio** incentiva o planejamento dos movimentos sem a possibilidade de retornar pelo histórico. Os recordes são separados por modo e dificuldade.

## Funcionalidades

- Interface gráfica com discos coloridos, destaques de seleção, mensagens de feedback e animações de movimento.
- Identificação do aluno e registro individual de partidas.
- Indicadores de movimentos atuais, esforço total, tempo e mínimo ideal.
- Histórico navegável e pontos de salvamento no Modo Livre.
- Salvamento automático e retomada de múltiplas partidas interrompidas.
- Pontuação, recordes e histórico com data e horário.
- Tutorial interativo com dois discos e demonstração da solução recursiva.
- Efeitos sonoros de clique e movimento sintetizados em memória, com controle de som, e opção de alto contraste.

### Acessibilidade

A opção **Alto Contraste**, localizada ao lado do controle de som, alterna entre a aparência padrão e o modo de alto contraste com fundo azul-escuro. Também pode ser acionada pela tecla `F2`. A alteração não interfere no progresso, na pontuação ou nos salvamentos. A preferência é mantida enquanto o programa estiver aberto.

### Controles

| Controle | Ação |
| --- | --- |
| Clique ou arraste | Mover um disco |
| `Ctrl + Z` | Desfazer movimento (Modo Livre) |
| `Ctrl + Y` | Refazer movimento (Modo Livre) |
| `Ctrl + S` | Salvar ponto (Modo Livre) |
| `F2` | Alternar o alto contraste |
| `Esc` | Retornar ao menu ou cancelar uma confirmação |

## Salvamento e histórico

Os dados são armazenados localmente no banco SQLite `dados/resultados.db`, criado automaticamente pelo jogo. Não é necessário instalar o SQLite separadamente.

Cada partida possui um identificador único e seu próprio salvamento. Iniciar uma nova partida não sobrescreve as partidas de outros alunos. O salvamento automático ocorre após alterações relevantes, a cada dez segundos durante o jogo, ao retornar ao menu e ao fechar normalmente o programa. No Modo Livre, o aluno também pode criar, substituir e restaurar um ponto de salvamento manual. O histórico lateral permite navegar entre os estados da partida em blocos de cinco movimentos; realizar um novo movimento após desfazer descarta os movimentos posteriores da linha do tempo.

A tela **Recordes e Partidas** distingue partidas concluídas de partidas em andamento. As concluídas exibem a data e a hora da conclusão; as interrompidas exibem o último salvamento e podem ser retomadas. O horário é apresentado no formato `DD/MM/AAAA às HH:MM`, conforme o horário local do computador.

A conclusão registra o resultado e remove os salvamentos da partida na mesma transação. O identificador de conclusão impede a retomada de estados antigos e a duplicação de resultados. A opção **Limpar Histórico** solicita confirmação e exclui apenas os resultados concluídos, preservando as partidas em andamento e seus checkpoints. Os identificadores das partidas finalizadas são mantidos para impedir a reativação de salvamentos antigos, mesmo após a limpeza do histórico.

O banco de dados de versões anteriores é atualizado automaticamente. Registros antigos sem nome ou data recebem indicações correspondentes, sem inventar informações. Resultados anteriores à introdução dos modos permanecem armazenados, mas não aparecem nos recordes dos dois modos. Salvamentos de partidas já concluídas são removidos automaticamente na migração. Recomenda-se realizar um backup antes de atualizar o jogo.

**Privacidade:** o nome do aluno aceita até 40 caracteres. Em atividades escolares, recomenda-se utilizar o primeiro nome ou um apelido. O banco de dados não deve ser publicado no GitHub.

## Recursos educacionais e pontuação

### Tutorial e recursividade

O tutorial guiado utiliza dois discos, destaca as torres corretas e permite acompanhar a demonstração automática da solução.

A solução da Torre de Hanói utiliza a decomposição de um problema em versões menores do mesmo problema. Para transferir `n` discos, o algoritmo move os `n - 1` discos menores para a torre auxiliar, transfere o maior disco para o destino e, por fim, move os discos restantes para o destino.

O número mínimo de movimentos é dado por:

$$
T(n) = 2^n - 1
$$

O algoritmo que gera a solução ótima possui complexidade de tempo $O(2^n)$. O tutorial demonstra esse processo sem registrar resultados no histórico de partidas.

### Sistema de pontuação

A pontuação avalia a eficiência do jogador ao resolver o desafio. Quanto mais próximo ele estiver do número mínimo de movimentos, maior será sua pontuação, até o limite de **1.000 pontos**.

- Concluir a partida com o número mínimo de movimentos garante 1.000 pontos.
- Realizar movimentos adicionais reduz a pontuação proporcionalmente.
- Movimentos refeitos também contam no esforço total.
- Desfazer movimentos ou restaurar pontos de salvamento não reduz o esforço já acumulado.
- O tempo de jogo é registrado separadamente e não interfere na pontuação.

Por exemplo, uma partida com três discos exige no mínimo sete movimentos:

| Esforço total | Pontuação |
| ---: | ---: |
| 7 movimentos | 1.000 pontos |
| 8 movimentos | 875 pontos |
| 10 movimentos | 700 pontos |
| 14 movimentos | 500 pontos |

A pontuação é arredondada para o inteiro mais próximo. O cronômetro contabiliza apenas o tempo de jogo, sem incluir o período no menu ou com o programa fechado.

## Tecnologias utilizadas

| Tecnologia | Finalidade |
| --- | --- |
| Python | Linguagem de programação e lógica do jogo |
| Pygame Community Edition (`pygame-ce`) | Interface gráfica, eventos, animações e áudio |
| SQLite | Armazenamento local de partidas e resultados |
| unittest | Testes automatizados |
| Git e GitHub | Controle de versão e desenvolvimento colaborativo |

## Instalação e execução

É necessário ter Python 3 instalado, acesso a um ambiente gráfico e conexão à internet para instalar as dependências, caso ainda não estejam disponíveis. A interface utiliza uma janela lógica de 1120 × 720 pixels com escalonamento pelo Pygame.

Clone o repositório:

```bash
git clone https://github.com/iamraissab/torre-de-hanoi.git
cd torre-de-hanoi
```

### Windows

```powershell
python -m pip install -r requirements.txt
python main.py
```

### Linux e macOS

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

### Compatibilidade com versões do Python

Durante o desenvolvimento, foram encontrados problemas na instalação do Pygame tradicional no Windows. A versão 2.6.1 do Pygame disponibiliza pacotes pré-compilados (*wheels*) para CPython até a versão 3.13. Em versões mais recentes, como o Python 3.14, a ausência de um pacote compatível pode fazer com que o `pip` tente compilar a biblioteca a partir do código-fonte, exigindo ferramentas de compilação adicionais.

Entre os erros observados durante a instalação, estão:

```text
ModuleNotFoundError: No module named 'setuptools._distutils.msvccompiler'
ERROR: Failed to build 'pygame' when getting requirements to build wheel
```

Para solucionar esse problema, o projeto utiliza o **Pygame Community Edition (`pygame-ce`)**, que disponibiliza pacotes pré-compilados para versões mais recentes do Python, incluindo a 3.14. A substituição mantém a importação `import pygame`, sem exigir mudanças nas importações do código-fonte.

Recomenda-se utilizar o Python 3.12, 3.13 ou 3.14, conforme a disponibilidade de pacotes compatíveis com o sistema operacional e a arquitetura do computador. A dependência já está definida em `requirements.txt`; não é necessário instalar o Pygame tradicional separadamente. Evite instalar as duas distribuições no mesmo ambiente Python, pois ambas fornecem o módulo `pygame`.

Caso haja dificuldades na instalação, verifique a versão do Python e atualize o `pip` antes de instalar novamente as dependências:

```bash
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

No Linux e macOS, utilize `python3` quando necessário.

Referências: [Pygame 2.6.1 no PyPI](https://pypi.org/project/pygame/2.6.1/) e [Pygame Community Edition no PyPI](https://pypi.org/project/pygame-ce/).

## Estrutura do projeto

```text
torre-de-hanoi/
├── dados/          # Persistência, histórico e salvamentos
├── interface/      # Interface gráfica, áudio e créditos
├── logica/         # Regras, movimentos e sessões de jogo
├── tests/          # Testes automatizados
├── tutor/          # Tutorial e algoritmo recursivo
├── main.py         # Ponto de entrada do jogo
├── requirements.txt
├── .gitignore
└── README.md
```

## Testes automatizados

A suíte contém 39 testes que abrangem as regras do jogo, soluções ótimas, modos de jogo, histórico de movimentos, checkpoints, pontuação, cronômetro, identificação do aluno, datas, persistência em SQLite e prevenção de resultados duplicados.

Para executar os testes:

```bash
python -m unittest discover -s tests -v
```

No Linux e macOS, utilize `python3` quando necessário. Os testes automatizados concentram-se na lógica e na persistência; a interface gráfica deve ser validada por meio da execução do jogo.

## Equipe

Projeto desenvolvido coletivamente pelos alunos da disciplina **Desenvolvimento e Artefato Tecnológico**, da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**, sob orientação da professora **Adria Ramos de Lyra**.

A relação de integrantes está disponível na tela de créditos do jogo.
