from xmlrpc.server import SimpleXMLRPCServer
import socketserver
import threading
import time
import random



LARGURA = 500
ALTURA = 500

RAQUETE_LARGURA = 10
RAQUETE_ALTURA = 80
BOLA_TAM = 10

FPS_SERVIDOR = 60
DT_ALVO = 1.0 / FPS_SERVIDOR

VELOCIDADE_RAQUETE = 420.0      # pixels por segundo
VELOCIDADE_BOLA_X = 260.0
VELOCIDADE_BOLA_Y = 220.0



class ThreadedXMLRPCServer(socketserver.ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True
    allow_reuse_address = True



estado = {
    "bola_x": LARGURA / 2 - BOLA_TAM / 2,
    "bola_y": ALTURA / 2 - BOLA_TAM / 2,
    "vel_x": VELOCIDADE_BOLA_X,
    "vel_y": VELOCIDADE_BOLA_Y,
    "raquete1_y": ALTURA / 2 - RAQUETE_ALTURA / 2,
    "raquete2_y": ALTURA / 2 - RAQUETE_ALTURA / 2,
    "dir1": 0,
    "dir2": 0,
    "placar1": 0,
    "placar2": 0,
    "jogadores": 0,
    "tick": 0,
    "timestamp": time.time()
}

lock = threading.Lock()


def limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


def resetar_bola(para_direita=True):
    estado["bola_x"] = LARGURA / 2 - BOLA_TAM / 2
    estado["bola_y"] = ALTURA / 2 - BOLA_TAM / 2
    estado["vel_x"] = VELOCIDADE_BOLA_X if para_direita else -VELOCIDADE_BOLA_X
    estado["vel_y"] = random.choice([-1, 1]) * VELOCIDADE_BOLA_Y



def conectarJogador():
    with lock:
        if estado["jogadores"] < 2:
            estado["jogadores"] += 1
            jogador_id = estado["jogadores"]
            print(f"Jogador {jogador_id} conectado")
            return jogador_id
        return -1


def moverRaquete(idJogador, direcao):
    direcao = int(direcao)

    if direcao < -1:
        direcao = -1
    elif direcao > 1:
        direcao = 1

    with lock:
        if idJogador == 1:
            estado["dir1"] = direcao
        elif idJogador == 2:
            estado["dir2"] = direcao

    return True


def obterEstadoDoJogo():
    with lock:
        return {
            "bola_x": round(estado["bola_x"], 2),
            "bola_y": round(estado["bola_y"], 2),
            "vel_x": round(estado["vel_x"], 2),
            "vel_y": round(estado["vel_y"], 2),
            "raquete1_y": round(estado["raquete1_y"], 2),
            "raquete2_y": round(estado["raquete2_y"], 2),
            "dir1": estado["dir1"],
            "dir2": estado["dir2"],
            "placar1": estado["placar1"],
            "placar2": estado["placar2"],
            "jogadores": estado["jogadores"],
            "tick": estado["tick"],
            "timestamp": estado["timestamp"]
        }



def atualizar_jogo():
    ultimo_tempo = time.perf_counter()
    proximo_tick = ultimo_tempo

    while True:
        agora = time.perf_counter()
        dt = agora - ultimo_tempo
        ultimo_tempo = agora

        with lock:
            # Movimento contínuo das raquetes
            estado["raquete1_y"] += estado["dir1"] * VELOCIDADE_RAQUETE * dt
            estado["raquete2_y"] += estado["dir2"] * VELOCIDADE_RAQUETE * dt

            estado["raquete1_y"] = limitar(estado["raquete1_y"], 0, ALTURA - RAQUETE_ALTURA)
            estado["raquete2_y"] = limitar(estado["raquete2_y"], 0, ALTURA - RAQUETE_ALTURA)

            # Movimento da bola
            estado["bola_x"] += estado["vel_x"] * dt
            estado["bola_y"] += estado["vel_y"] * dt

            # Colisão topo/baixo
            if estado["bola_y"] <= 0:
                estado["bola_y"] = 0
                estado["vel_y"] *= -1

            elif estado["bola_y"] + BOLA_TAM >= ALTURA:
                estado["bola_y"] = ALTURA - BOLA_TAM
                estado["vel_y"] *= -1

            # Posições das raquetes
            x_raquete1 = 10
            x_raquete2 = LARGURA - 20

            # Colisão com raquete esquerda
            if (
                estado["vel_x"] < 0 and
                estado["bola_x"] <= x_raquete1 + RAQUETE_LARGURA and
                estado["bola_x"] + BOLA_TAM >= x_raquete1 and
                estado["raquete1_y"] <= estado["bola_y"] + BOLA_TAM and
                estado["bola_y"] <= estado["raquete1_y"] + RAQUETE_ALTURA
            ):
                estado["bola_x"] = x_raquete1 + RAQUETE_LARGURA

                centro_bola = estado["bola_y"] + BOLA_TAM / 2
                centro_raquete = estado["raquete1_y"] + RAQUETE_ALTURA / 2
                impacto = (centro_bola - centro_raquete) / (RAQUETE_ALTURA / 2)

                estado["vel_x"] = abs(estado["vel_x"])
                estado["vel_y"] = impacto * 300

            # Colisão com raquete direita
            if (
                estado["vel_x"] > 0 and
                estado["bola_x"] + BOLA_TAM >= x_raquete2 and
                estado["bola_x"] <= x_raquete2 + RAQUETE_LARGURA and
                estado["raquete2_y"] <= estado["bola_y"] + BOLA_TAM and
                estado["bola_y"] <= estado["raquete2_y"] + RAQUETE_ALTURA
            ):
                estado["bola_x"] = x_raquete2 - BOLA_TAM

                centro_bola = estado["bola_y"] + BOLA_TAM / 2
                centro_raquete = estado["raquete2_y"] + RAQUETE_ALTURA / 2
                impacto = (centro_bola - centro_raquete) / (RAQUETE_ALTURA / 2)

                estado["vel_x"] = -abs(estado["vel_x"])
                estado["vel_y"] = impacto * 300

            # Pontuação
            if estado["bola_x"] + BOLA_TAM < 0:
                estado["placar2"] += 1
                resetar_bola(para_direita=True)

            elif estado["bola_x"] > LARGURA:
                estado["placar1"] += 1
                resetar_bola(para_direita=False)

            estado["tick"] += 1
            estado["timestamp"] = time.time()

        proximo_tick += DT_ALVO
        tempo_espera = proximo_tick - time.perf_counter()

        if tempo_espera > 0:
            time.sleep(tempo_espera)
        else:
            proximo_tick = time.perf_counter()



server = ThreadedXMLRPCServer(("0.0.0.0", 8000), allow_none=True, logRequests=False)

server.register_function(conectarJogador)
server.register_function(moverRaquete)
server.register_function(obterEstadoDoJogo)

print("Servidor rodando em 0.0.0.0:8000 ...")

threading.Thread(target=atualizar_jogo, daemon=True).start()

server.serve_forever()