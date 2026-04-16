import sys
import time
import threading
import xmlrpc.client
import pygame


SERVIDOR_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/"

LARGURA = 500
ALTURA = 500

RAQUETE_LARGURA = 10
RAQUETE_ALTURA = 80
BOLA_TAM = 10

RENDER_FPS = 60
POLL_HZ = 30
VELOCIDADE_RAQUETE = 420.0


estado_lock = threading.Lock()
estado_rede = None
tempo_ultimo_estado = 0.0
rodando = True
erro_rede = None


def limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


def loop_polling(proxy):
    global estado_rede, tempo_ultimo_estado, rodando, erro_rede

    intervalo = 1.0 / POLL_HZ

    while rodando:
        inicio = time.perf_counter()

        try:
            novo_estado = proxy.obterEstadoDoJogo()
            with estado_lock:
                estado_rede = novo_estado
                tempo_ultimo_estado = time.perf_counter()
                erro_rede = None
        except Exception as e:
            with estado_lock:
                erro_rede = str(e)

        gasto = time.perf_counter() - inicio
        espera = intervalo - gasto
        if espera > 0:
            time.sleep(espera)


def main():
    global rodando

    proxy_input = xmlrpc.client.ServerProxy(SERVIDOR_URL, allow_none=True)
    proxy_poll = xmlrpc.client.ServerProxy(SERVIDOR_URL, allow_none=True)

    try:
        jogador_id = proxy_input.conectarJogador()
    except Exception as e:
        print("Erro ao conectar no servidor:", e)
        return

    if jogador_id == -1:
        print("Servidor cheio. Já existem 2 jogadores conectados.")
        return

    print(f"Conectado como Jogador {jogador_id}")

    thread_rede = threading.Thread(target=loop_polling, args=(proxy_poll,), daemon=True)
    thread_rede.start()

    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption(f"Pong XML-RPC - Jogador {jogador_id}")
    relogio = pygame.time.Clock()
    fonte = pygame.font.SysFont("Arial", 28)
    fonte_menor = pygame.font.SysFont("Arial", 18)

    direcao_atual = 0

    while rodando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False

        teclas = pygame.key.get_pressed()

        nova_direcao = 0
        if teclas[pygame.K_w] or teclas[pygame.K_UP]:
            nova_direcao = -1
        elif teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
            nova_direcao = 1

        if nova_direcao != direcao_atual:
            direcao_atual = nova_direcao
            try:
                proxy_input.moverRaquete(jogador_id, direcao_atual)
            except Exception:
                pass

        with estado_lock:
            snapshot = dict(estado_rede) if estado_rede is not None else None
            t_snapshot = tempo_ultimo_estado
            erro = erro_rede

        tela.fill((20, 20, 20))

        pygame.draw.line(tela, (70, 70, 70), (LARGURA // 2, 0), (LARGURA // 2, ALTURA), 2)

        if snapshot is not None:
            lag = time.perf_counter() - t_snapshot
            lag = min(lag, 0.10)

            bola_x = snapshot["bola_x"] + snapshot["vel_x"] * lag
            bola_y = snapshot["bola_y"] + snapshot["vel_y"] * lag

            r1_y = snapshot["raquete1_y"] + snapshot["dir1"] * VELOCIDADE_RAQUETE * lag
            r2_y = snapshot["raquete2_y"] + snapshot["dir2"] * VELOCIDADE_RAQUETE * lag

            bola_x = limitar(bola_x, 0, LARGURA - BOLA_TAM)
            bola_y = limitar(bola_y, 0, ALTURA - BOLA_TAM)
            r1_y = limitar(r1_y, 0, ALTURA - RAQUETE_ALTURA)
            r2_y = limitar(r2_y, 0, ALTURA - RAQUETE_ALTURA)

            cor_j1 = (80, 220, 120) if jogador_id == 1 else (240, 240, 240)
            cor_j2 = (80, 220, 120) if jogador_id == 2 else (240, 240, 240)

            pygame.draw.rect(tela, cor_j1, (10, int(r1_y), RAQUETE_LARGURA, RAQUETE_ALTURA))
            pygame.draw.rect(tela, cor_j2, (LARGURA - 20, int(r2_y), RAQUETE_LARGURA, RAQUETE_ALTURA))
            pygame.draw.rect(tela, (255, 180, 60), (int(bola_x), int(bola_y), BOLA_TAM, BOLA_TAM))

            texto_placar = fonte.render(
                f'{snapshot["placar1"]}   x   {snapshot["placar2"]}',
                True,
                (255, 255, 255)
            )
            tela.blit(texto_placar, (LARGURA // 2 - texto_placar.get_width() // 2, 20))

            texto_jogador = fonte_menor.render(
                f"Você é o jogador {jogador_id}",
                True,
                (200, 200, 200)
            )
            tela.blit(texto_jogador, (10, 10))

            texto_poll = fonte_menor.render(
                f"Polling: {POLL_HZ} Hz | Render: {RENDER_FPS} FPS",
                True,
                (160, 160, 160)
            )
            tela.blit(texto_poll, (10, ALTURA - 28))

        else:
            texto = fonte.render("Aguardando estado do servidor...", True, (255, 255, 255))
            tela.blit(texto, (40, ALTURA // 2 - 20))

        if erro:
            texto_erro = fonte_menor.render(f"Erro de rede: {erro}", True, (255, 80, 80))
            tela.blit(texto_erro, (10, ALTURA - 50))

        pygame.display.flip()
        relogio.tick(RENDER_FPS)

    try:
        proxy_input.moverRaquete(jogador_id, 0)
    except Exception:
        pass

    pygame.quit()


if __name__ == "__main__":
    main()