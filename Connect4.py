import cv2
import mediapipe as mp
import pygame
import numpy as np
import math
import random
import sys
import textwrap

#Game Settings
ROWS, COLS = 6, 7

TILE_SIZE = 80
WIDTH = COLS * TILE_SIZE
BOARD_HEIGHT = (ROWS + 1) * TILE_SIZE
PANEL_HEIGHT = 180
HEIGHT = BOARD_HEIGHT + PANEL_HEIGHT

PLAYER, AI, EMPTY = 1, 2, 0

print("--- Connect 4 AI Setup ---")
try:
    K_DEPTH = int(input("Enter search depth (K) [e.g., 3 or 4]: "))
except:
    K_DEPTH = 4 

algo_choice = input("Use Alpha-Beta Pruning? (y/n): ").lower()
USE_PRUNING = True if algo_choice == 'y' else False
print(f"Game starting with Depth: {K_DEPTH}, Pruning: {USE_PRUNING}")
print("--------------------------")

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"Connect 4 AI (Depth: {K_DEPTH}, Pruning: {USE_PRUNING})")

font = pygame.font.Font(None, 75)
small_font = pygame.font.Font(None, 20)

# minimax trace
minimax_trace = []

# scroll state
trace_scroll = 0
TRACE_LINE_HEIGHT = 18
TRACE_PADDING = 10

def create_board(): return np.zeros((ROWS, COLS))
def drop_piece(board, row, col, piece): board[row][col] = piece
def is_valid_location(board, col): return board[ROWS-1][col] == 0
def get_next_open_row(board, col):
    for r in range(ROWS):
        if board[r][col] == 0:
            return r
#Hurestic
def winning_move(board, piece):
    for c in range(COLS-3):
        for r in range(ROWS):
            if all(board[r][c+i] == piece for i in range(4)): return True
    for c in range(COLS):
        for r in range(ROWS-3):
            if all(board[r+i][c] == piece for i in range(4)): return True
    for c in range(COLS-3):
        for r in range(ROWS-3):
            if all(board[r+i][c+i] == piece for i in range(4)): return True
            if all(board[r+3-i][c+i] == piece for i in range(4)): return True
    return False

def evaluate_window(window, piece):
    score = 0
    opp_piece = PLAYER if piece == AI else AI
    if window.count(piece) == 4: score += 100
    elif window.count(piece) == 3 and window.count(EMPTY) == 1: score += 5
    elif window.count(piece) == 2 and window.count(EMPTY) == 2: score += 2
    if window.count(opp_piece) == 3 and window.count(EMPTY) == 1: score -= 4
    return score

def score_position(board, piece):
    score = 0
    center = [int(i) for i in list(board[:, COLS//2])]
    score += center.count(piece) * 3

    for r in range(ROWS):
        row_array = [int(i) for i in list(board[r,:])]
        for c in range(COLS-3):
            score += evaluate_window(row_array[c:c+4], piece)

    for c in range(COLS):
        col_array = [int(i) for i in list(board[:,c])]
        for r in range(ROWS-3):
            score += evaluate_window(col_array[r:r+4], piece)

    for r in range(ROWS-3):
        for c in range(COLS-3):
            score += evaluate_window([board[r+i][c+i] for i in range(4)], piece)
            score += evaluate_window([board[r+3-i][c+i] for i in range(4)], piece)

    return score

# ---- MINIMAX ----
def minimax(board, depth, alpha, beta, maximizingPlayer, use_pruning=True):
    valid_locations = [c for c in range(COLS) if is_valid_location(board, c)]
    is_terminal = winning_move(board, PLAYER) or winning_move(board, AI) or len(valid_locations) == 0
    
    if depth == 0 or is_terminal:
        if is_terminal:
            if winning_move(board, AI): return (None, 10000)
            elif winning_move(board, PLAYER): return (None, -1000)
            else: return (None, 0)
        else:
            return (None, score_position(board, AI))

    indent = "  " * (K_DEPTH - depth)

    if maximizingPlayer:
        value = -math.inf
        column = random.choice(valid_locations)
        for col in valid_locations:
            row = get_next_open_row(board, col)
            b_copy = board.copy()
            drop_piece(b_copy, row, col, AI)
            new_score = minimax(b_copy, depth-1, alpha, beta, False, use_pruning)[1]

            if new_score > value:
                value = new_score
                column = col

            if use_pruning:
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
        
        if depth >= K_DEPTH - 1:
            minimax_trace.append(f"{indent}Max Node (Depth {depth}) -> Col {column}, Score {value}")

        return column, value

    else:
        value = math.inf
        column = random.choice(valid_locations)
        for col in valid_locations:
            row = get_next_open_row(board, col)
            b_copy = board.copy()
            drop_piece(b_copy, row, col, PLAYER)
            new_score = minimax(b_copy, depth-1, alpha, beta, True, use_pruning)[1]

            if new_score < value:
                value = new_score
                column = col

            if use_pruning:
                beta = min(beta, value)
                if alpha >= beta:
                    break

        if depth >= K_DEPTH - 1:
            minimax_trace.append(f"{indent}Min Node (Depth {depth}) -> Col {column}, Score {value}")

        return column, value

# ---- DRAW BOARD ----
def draw_board(board):
    for c in range(COLS):
        for r in range(ROWS):
            pygame.draw.rect(screen, (0,0,255), (c*TILE_SIZE, r*TILE_SIZE+TILE_SIZE, TILE_SIZE, TILE_SIZE))
            pygame.draw.circle(screen, (0,0,0), (int(c*TILE_SIZE+TILE_SIZE/2),
                                                int(r*TILE_SIZE+TILE_SIZE+TILE_SIZE/2)), 40)
    for c in range(COLS):
        for r in range(ROWS):
            if board[r][c] == PLAYER:
                pygame.draw.circle(screen, (255,0,0), (int(c*TILE_SIZE+TILE_SIZE/2),
                                                    BOARD_HEIGHT - int(r*TILE_SIZE+TILE_SIZE/2)), 40)
            elif board[r][c] == AI:
                pygame.draw.circle(screen, (255,255,0), (int(c*TILE_SIZE+TILE_SIZE/2),
                                                        BOARD_HEIGHT - int(r*TILE_SIZE+TILE_SIZE/2)), 40)
    pygame.display.update()

# ---- TREE PANEL UNDER GAME ----
def draw_tree_panel(scroll):
    panel_y = BOARD_HEIGHT
    panel = pygame.Surface((WIDTH, PANEL_HEIGHT), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 220))

    wrapped = []
    max_chars = int((WIDTH - 2 * TRACE_PADDING) / 8)

    for line in minimax_trace:
        wrapped.extend(textwrap.wrap(line, max_chars))

    total_height = len(wrapped) * TRACE_LINE_HEIGHT
    max_scroll = max(0, total_height - (PANEL_HEIGHT - 2 * TRACE_PADDING))
    scroll = max(0, min(scroll, max_scroll))

    y = TRACE_PADDING - scroll
    for txt in wrapped:
        surf = small_font.render(txt, True, (255,255,255))
        if TRACE_PADDING <= y <= PANEL_HEIGHT - TRACE_PADDING:
            panel.blit(surf, (TRACE_PADDING, y))
        y += TRACE_LINE_HEIGHT

    screen.blit(panel, (0, panel_y))
    pygame.display.update()
    return scroll


# ---- CAMERA ----
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
cap = cv2.VideoCapture(0)

board = create_board()
turn = PLAYER
current_col = 3
can_drop = True
game_over = False

# ---- MAIN LOOP ----
while not game_over:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4:
                trace_scroll -= 40
            elif event.button == 5:
                trace_scroll += 40

    success, img = cap.read()
    if not success:
        continue

    img = cv2.flip(img, 1)
    results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

    fist_detected = False

    if results.multi_hand_landmarks:
        hand = results.multi_hand_landmarks[0]
        h, w, _ = img.shape

        idx_x = int(hand.landmark[8].x * w)
        idx_y = int(hand.landmark[8].y * h)

        current_col = int((idx_x / w) * COLS)
        current_col = max(0, min(current_col, COLS-1))
        #fingers_folded = [hand.landmark[i].y > hand.landmark[i-2].y for i in [12, 16, 20]]
        finger_folded = [hand.landmark[8].y > hand.landmark[6].y]
        fist_detected = all(finger_folded)

        #Drop & Move Drawing
        color = (0, 0, 255) if fist_detected else (0, 255, 0)
        cv2.circle(img, (idx_x, idx_y), 15, color, -1) 
        cv2.putText(img, "DROP" if fist_detected else "MOVE", (idx_x - 20, idx_y - 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    cv2.imshow("Hand Control", img)
    if cv2.waitKey(1) == 27:
        break

    if turn == PLAYER:
        pygame.draw.rect(screen, (0,0,0), (0,0,WIDTH,TILE_SIZE))
        pygame.draw.circle(screen, (255,0,0), (int(current_col*TILE_SIZE+TILE_SIZE/2), int(TILE_SIZE/2)), 40)

        draw_board(board)
        trace_scroll = draw_tree_panel(trace_scroll)

        if fist_detected and can_drop:
            if is_valid_location(board, current_col):
                row = get_next_open_row(board, current_col)
                drop_piece(board, row, current_col, PLAYER)

                if winning_move(board, PLAYER):
                    label = font.render("PLAYER WINS!", True, (255,0,0))
                    screen.blit(label, (40,10))
                    game_over = True

                turn = AI 
                can_drop = False

        if not fist_detected:
            can_drop = True

    else:  # AI TURN
        minimax_trace.clear()
        trace_scroll = 0

        col, _ = minimax(board, K_DEPTH, -math.inf, math.inf, True, use_pruning=USE_PRUNING)

        if is_valid_location(board, col):
            row = get_next_open_row(board, col)
            drop_piece(board, row, col, AI)

            if winning_move(board, AI):
                label = font.render("AI WINS!", True, (255,255,0))
                screen.blit(label, (40,10))
                game_over = True

            draw_board(board)
            trace_scroll = draw_tree_panel(trace_scroll)
            turn = PLAYER

    if game_over:
        pygame.display.update()
        pygame.time.wait(3500)

cap.release()
cv2.destroyAllWindows()
pygame.quit()
