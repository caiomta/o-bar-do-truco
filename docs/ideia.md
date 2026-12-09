# Game Design Document (GDD): O Bar do Truco

> Documento vivo. Os trechos marcados com ⏳ dependem de issues ainda abertas e serão atualizados quando elas forem concluídas.

## 1. Visão geral

* **Título:** O Bar do Truco
* **Gênero:** jogo de cartas (Truco Paulista) com exploração 2D e comédia narrativa
* **Protagonista:** **Gartô Baleno**, um jogador de truco lendário, porém atualmente na pior
* **Dono do bar e chefe final:** **Sr. Ovudo Dumpty**, um ovo muito malandro
* **Tecnologia:** Python 3.12 e pygame-ce, código orientado a objetos

### Sinopse

Há um mês, a esposa de Gartô Baleno terminou o relacionamento. Afogando as mágoas no **Bar do Truco**, ele acumulou uma dívida de **R$ 5.000** em bebidas, apostas e péssimas decisões.

Agora a ex-esposa quer reatar, e Gartô não tem coragem de recomeçar carregando essa conta. O Sr. Ovudo Dumpty propõe um desafio: **se Gartô vencer as 3 mesas do bar e depois derrotá-lo no desafio final, a dívida será perdoada.**

---

## 2. Loop de jogo

1. **Exploração do bar:** Gartô anda pelo salão, conversa com os frequentadores e escolhe uma mesa.
2. **Diálogo de apresentação:** antes de cada partida, uma cena de diálogo apresenta o parceiro e os adversários da mesa.
3. **Partida de truco:** Gartô joga uma partida de Truco Paulista 2v2.
4. **Recompensa:** cada mesa vencida dá **1 moeda** e **1 item especial**, que vai para o inventário.
5. **Desafio final:** com as **3 moedas**, a mesa do Sr. Ovudo Dumpty é liberada.

Mesa já vencida não pode ser jogada de novo. A mesa do Ovudo fica trancada até Gartô ter as 3 moedas.

⏳ A costura completa do loop (mapa → diálogo → mesa → recompensa → bar) é a **#27** (@caiomta). A ligação mapa → diálogo → mesa está na **PR #59**, aguardando aprovação.

---

## 3. O truco: Truco Paulista 2v2

O rascunho inicial previa "cada um por si" com 4 jogadores. A equipe trocou para o **Truco Paulista em duplas**:

* **Duplas:** Gartô e um **parceiro** (bot) contra **dois adversários** (bots).
* **Cartas:** baralho de 40 cartas, 3 cartas por jogador, com **vira** e **manilha** definida pela vira.
* **Mão:** melhor de 3 vazas. A dupla que chegar a **12 pontos** vence a partida.
* **Apostas:** truco (3), seis (6), nove (9) e doze (12). A dupla que recebe o pedido pode aceitar, correr ou aumentar.
* **Mão de 11:** a dupla com 11 pontos vê as cartas do parceiro e decide se joga.
* **Mão de Ferro:** quando as duas duplas têm 11 pontos, todos jogam sem ver as próprias cartas.
* **Sinais:** Gartô pode mandar sinais ao parceiro para combinar a jogada.

⏳ Pendências desta seção:
* layout da mesa 2v2: **#19**, na **PR #70**, aguardando aprovação;
* controles de jogada, turnos dos bots e apostas: **#20** (@willianabeatriz), na PR #67;
* sinais para o parceiro e reações dos bots: **#21** (@willianabeatriz), na PR #65;
* IA do parceiro e sistema de sinais: **#12** (@caiomta).

---

## 4. Elenco

Os adversários são caricaturas inspiradas na cultura pop e em pessoas da equipe. Cada mesa tem um **parceiro exclusivo** de Gartô.

| Mesa | Parceiro de Gartô | Adversários |
|------|-------------------|-------------|
| Mesa 1 | Fernanda | Zé Vinicius e Natalia |
| Mesa 2 | D'Arby Apostador | Williana e Lucas |
| Mesa 3 | Tsuneide | Seu Madrugada e Tirion Lannistrago |
| Desafio final | Caio | Sr. Ovudo Dumpty e Deadpinga |

⏳ Este elenco é a **proposta** dos diálogos da **PR #59** (aguardando aprovação). O elenco definitivo nas partidas (`data/tables.py`) é a **#24** (@jva2-cyber). Hoje as mesas ainda usam nomes provisórios.

### Estilos de jogo dos bots

* **Agressivo:** pede truco cedo, mesmo com cartas baixas.
* **Calculista:** só aposta com manilha na mão, mas entrega sinais quando está nervoso.
* **Caótico:** imprevisível por causa da bebida; joga cartas altas sem critério.

⏳ A IA dos adversários (bebedeira, arquétipos e blefe) é a **#13** (@0guruzet).

---

## 5. Itens especiais

Cada mesa preliminar dá um item. Os itens são guardados no inventário e usados na mesa de truco.

| Item | Mesa de origem | Efeito |
|------|----------------|--------|
| Óculos de Raio-X | Mesa 1 | Revela uma carta da mão de um adversário na rodada atual. |
| Cachaça da Casa | Mesa 2 | Anula um pedido de aumento de truco feito pelos adversários. |
| Baralho Marcado | Mesa 3 | Troca a vira da rodada atual, mudando a manilha. |

⏳ Pendências desta seção:
* efeitos protótipo no motor: **#14** (@nataliabourbon);
* poderes definitivos na mesa do Boss: **#25** (@0guruzet);
* overlay do inventário: **#18** (@0guruzet), na PR #68.

---

## 6. Finais

### Final feliz: O Perdão Limpo
* **Condição:** Gartô vence as 3 mesas e derrota o Sr. Ovudo Dumpty.
* **Desfecho:** o Ovudo rasga a comanda de R$ 5.000 na frente de todos. Gartô sai de cabeça erguida, pronto para reatar com a esposa de forma honesta.

### Final da derrota: O Cafajeste de Quinta Categoria
* **Condição:** Gartô perde uma mesa decisiva ou é derrotado pelo Sr. Ovudo Dumpty.
* **Desfecho:** ainda devendo os R$ 5.000, a verdade vem à tona. A esposa desiste de vez e o deixa sozinho no balcão com a conta.

⏳ Pendências desta seção:
* roteiros dos finais: **#26** (@jva2-cyber e @mfss95), com os diálogos na **PR #59**, aguardando aprovação;
* batalha final e disparo dos finais: **#28** (@nataliabourbon);
* gatilho imediato de derrota: **#23** (@caiomta);
* telas de fim de jogo e reinício: **#22** (@jva2-cyber), na PR #66.

---

## 7. Direção de arte e áudio

* **Arte:** pixel art de boteco, com sprites do bar, cartas e retratos dos personagens (concluída na #45).
* ⏳ **Áudio:** trilha sonora de boteco e efeitos sonoros: **#46** (@jva2-cyber).
