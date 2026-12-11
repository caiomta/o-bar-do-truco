# Game Design Document (GDD): O Bar do Truco

> Documento de design do jogo, atualizado com o que foi entregue na `main`.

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

Perder qualquer partida leva direto ao final da derrota (#23, PR #88). Nas telas finais, **Jogar Novamente** zera o progresso e devolve Gartô ao início do bar.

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

Os sinais disponíveis são **Faz a primeira!**, **Segura / Tô fraco**, **Pode trucar!** e **Tenho manilha!** (teclas `F1` a `F4` ou clique no painel). O parceiro responde ao sinal e leva o sinal em conta nas próximas jogadas.

Entregue em: motor e apostas (#10, #11), controles e turnos (#20), IA do parceiro e sinais no motor (#12), interface de sinais e reações dos bots (#21).

---

## 4. Elenco

Os adversários são caricaturas inspiradas na cultura pop e em pessoas da equipe. Cada mesa tem um **parceiro exclusivo** de Gartô.

| Mesa | Parceiro de Gartô | Adversários |
|------|-------------------|-------------|
| Mesa 1 | Fernanda | Zé Vinicius e Natalia |
| Mesa 2 | D'Arby Apostador | Williana e Lucas |
| Mesa 3 | Tsuneide | Seu Madrugada e Tirion Lannistrago |
| Desafio final | Caio | Sr. Ovudo Dumpty e Deadpinga |

O elenco está configurado em `data/tables.py` (#24).

### Estilos de jogo dos bots

* **Agressivo:** pede truco cedo, mesmo com cartas baixas.
* **Calculista:** só aposta com manilha na mão, mas entrega sinais quando está nervoso.
* **Caótico:** imprevisível por causa da bebida; joga cartas altas sem critério.
* **Chefe:** o Sr. Ovudo Dumpty, com comportamento próprio de Boss.

Cada bot tem um **nível de bebedeira** que deixa as decisões mais imprevisíveis e aumenta o blefe. Na mesa, uma etiqueta acima do retrato mostra o arquétipo e a bebedeira, e balões mostram falas e "tiques" que podem denunciar um blefe (#13, #21).

---

## 5. Itens especiais

Cada mesa preliminar dá um item. Os itens são guardados no inventário e usados na partida contra o Sr. Ovudo Dumpty.

| Item | Mesa de origem | Efeito |
|------|----------------|--------|
| Óculos de Raio-X | Mesa 1 | Revela uma carta da mão de um adversário na rodada atual. |
| Cachaça da Casa | Mesa 2 | Anula um pedido de aumento de truco feito pelos adversários. |
| Baralho Marcado | Mesa 3 | Troca a vira da rodada atual, mudando a manilha. |

O inventário (tecla `I`) mostra moedas, a quantidade de cada tipo de item e permite usar os itens na mesa do Boss. Entregue em: overlay do inventário (#18), efeitos no motor (#14) e regras finais dos itens (#25).

---

## 6. Finais

### Final feliz: O Perdão Limpo
* **Condição:** Gartô vence as 3 mesas e derrota o Sr. Ovudo Dumpty.
* **Desfecho:** o Ovudo perdoa a dívida de R$ 5.000 na frente de todos. Gartô sai de cabeça erguida, pronto para reatar com a esposa de forma honesta.

### Final da derrota: O Cafajeste de Quinta Categoria
* **Condição:** Gartô perde qualquer partida, numa mesa preliminar ou contra o Sr. Ovudo Dumpty.
* **Desfecho:** ainda devendo os R$ 5.000, a verdade vem à tona. A esposa desiste de vez e o deixa sozinho no balcão com a conta.

Cada final tem uma cutscene própria (`desafio_final_vitoria.json` e `desafio_final_derrota.json`, #26) seguida da tela de vitória ou derrota (#22). A batalha final e o disparo dos finais são a #28; o gatilho imediato de derrota é a #23.

---

## 7. Direção de arte e áudio

* **Arte:** pixel art de boteco, com sprites do bar, cartas e retratos dos personagens (concluída na #45).
* **Áudio:** trilhas para o menu, o bar e o desafio final, efeitos sonoros para cartas, truco, sinais, moedas, itens, vitória e derrota, e tecla `M` para ligar/desligar o som (#46, #79).
