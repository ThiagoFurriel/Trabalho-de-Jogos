from collections import deque
from math import ceil, sin

import pygame

from Trab5_GridDupla.dual_grid import DualGrid, TILE_SIZE

from .arm import Bone, FABRIKSolver, Vector
from .levels import LEVELS
from .navigation import Cell, Grid, Path, astar


ORIGIN = (0, 40)
GAME_TITLE = "Resgate no Lago"
SPEED = 205
SIZE = (18 * TILE_SIZE, 12 * TILE_SIZE + ORIGIN[1])
BACKGROUND = (30, 29, 25)
PAPER = (245, 244, 229)
INK = (38, 53, 43)
SECONDARY = (76, 87, 73)
TEXT = (235, 246, 242)
MINT = (139, 243, 211)
GOLD = (255, 209, 111)
MENU_BOX = pygame.Rect(110, 46, 500, 428)
MENU_PLAY = pygame.Rect(140, 392, 180, 44)
MENU_SECONDARY = pygame.Rect(332, 392, 152, 44)
RESULT_PRIMARY = pygame.Rect(162, 318, 216, 50)
RESULT_MENU = pygame.Rect(392, 318, 166, 50)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode(SIZE)
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()
        fonts = "tahoma,dejavusans"
        self.title = pygame.font.SysFont(fonts, 32, bold=True)
        self.body = pygame.font.SysFont(fonts, 18)
        self.small = pygame.font.SysFont(fonts, 15)
        self.timer_font = pygame.font.Font(None, 19)
        self.shade = pygame.Surface(SIZE, pygame.SRCALPHA)
        self.shade.fill((21, 21, 17, 165))
        self.show_path = True
        self.running = True
        self.menu_open = True
        self.campaign_started = False
        self.load_level(0)

    def load_level(self, index):
        self.level_index = index
        self.level = LEVELS[index]
        layout = self.level.layout
        self.world = DualGrid(width=len(layout[0]), height=len(layout))
        self.world.cells = [[int(tile in "#o") for tile in line] for line in layout]
        self.world.rebuild()
        self.grid = Grid(self.world.cells, TILE_SIZE, ORIGIN)
        self.base = next(self.grid.get_cell(row, line.index("B"))
                         for row, line in enumerate(layout) if "B" in line)
        self.sample_cells = {
            self.grid.get_cell(row, col)
            for row, line in enumerate(layout)
            for col, tile in enumerate(line) if tile == "o"
        }
        self.reset()

    def reset(self):
        self.samples = self.sample_cells.copy()
        self.cell = self.base
        self.position = Vector(self.cell.rect.center)
        self.route = deque()
        self.sample_target = None
        self.root = Bone(self.position, self.position + (0, -22))
        middle = Bone((0, 0), (19, 0), parent=self.root)
        tip = Bone((0, 0), (0, 14), parent=middle)
        self.arm = FABRIKSolver(tip)
        self.arm_target = self.position + (17, 12)
        self.arm.solve(self.arm_target)
        self.phase = "ready"
        self.remaining = self.level.time_limit

    def move_to(self, goal):
        if self.sample_target is not None or goal.value == Cell.BLOCKED:
            return

        # Ao mudar de rota, termine o trecho em curso antes de fazer a curva.
        committed = self.route[0] if self.position != self.cell.rect.center else None
        route = astar(self.grid, committed or self.cell, goal)
        if route is None:
            return
        self.route = deque(route)
        if committed is not None:
            self.route.appendleft(committed)
        if self.route and self.phase == "ready":
            self.phase = "playing"

    def can_collect(self, cell):
        return (not self.route and self.sample_target is None and cell in self.samples
                and cell in self.grid.four_adjacent(self.cell))

    def collect(self, cell):
        if not self.can_collect(cell):
            return
        self.phase = "playing"
        self.sample_target = cell

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return

        key = event.key if event.type == pygame.KEYDOWN else None
        click = event.pos if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 else None
        if self.menu_open:
            if key in (pygame.K_RETURN, pygame.K_SPACE) or (click and MENU_PLAY.collidepoint(click)):
                self.menu_open = False
                self.campaign_started = True
            elif click and MENU_SECONDARY.collidepoint(click):
                if self.campaign_started:
                    self.load_level(0)
                    self.menu_open = False
                else:
                    self.running = False
            elif key == pygame.K_ESCAPE:
                if self.campaign_started:
                    self.menu_open = False
                else:
                    self.running = False
            return

        if key == pygame.K_ESCAPE:
            self.menu_open = True
        elif key == pygame.K_r:
            self.reset()
        elif self.phase in ("won", "lost"):
            if key == pygame.K_RETURN or (click and RESULT_PRIMARY.collidepoint(click)):
                if self.phase == "won":
                    self.load_level((self.level_index + 1) % len(LEVELS))
                else:
                    self.reset()
            elif click and RESULT_MENU.collidepoint(click):
                self.menu_open = True
        elif key == pygame.K_p:
            self.show_path = not self.show_path
        elif event.type == pygame.MOUSEBUTTONDOWN:
            cell = self.grid.cell_at(event.pos)
            if cell is not None:
                if event.button == 1:
                    self.move_to(cell)
                elif event.button == 3:
                    self.collect(cell)

    def update(self, dt):
        if self.menu_open or self.phase != "playing":
            return
        self.remaining = max(0, self.remaining - dt)
        if self.remaining == 0:
            self.phase = "lost"
            return

        travel = SPEED * dt
        while self.route and travel > 0:
            step = self.route[0]
            distance = self.position.distance_to(step.rect.center)
            self.position.move_towards_ip(step.rect.center, travel)
            travel -= distance
            if self.position == step.rect.center:
                self.cell = self.route.popleft()

        self.arm_target += self.position - self.root.origin
        self.root.origin = self.position.copy()
        goal = (Vector(self.sample_target.rect.center) if self.sample_target
                else self.position + (17, 12))
        self.arm_target.move_towards_ip(goal, 135 * dt)
        self.arm.solve(self.arm_target)
        if self.sample_target and self.arm.bones[-1].end_position.distance_to(goal) < 2:
            self.samples.remove(self.sample_target)
            self.sample_target = None

        if not self.samples and not self.route and self.cell is self.base:
            self.phase = "won"

    def write(self, text, pos, font, color):
        self.screen.blit(font.render(text, True, color), pos)

    def button(self, rect, label, primary=False):
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        if primary:
            color = (51, 90, 59) if hovered else (37, 68, 44)
        else:
            color = (217, 217, 198) if hovered else (230, 230, 213)
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        caption = self.body.render(label, True, PAPER if primary else INK)
        self.screen.blit(caption, caption.get_rect(center=rect.center))

    def draw_menu(self):
        self.screen.blit(self.shade, (0, 0))
        pygame.draw.rect(self.screen, PAPER, MENU_BOX, border_radius=8)
        self.write(GAME_TITLE, (139, 70), self.title, INK)
        self.write("Recolha as cápsulas e volte à base antes", (140, 125), self.body, SECONDARY)
        self.write("que a bateria acabe.", (140, 151), self.body, SECONDARY)

        pygame.draw.line(self.screen, (206, 209, 187), (140, 192), (580, 192))
        self.write("Como jogar", (140, 206), self.body, INK)
        controls = (
            ("Clique esquerdo", "Andar até o ponto escolhido na grama"),
            ("Clique direito", "Pegar a cápsula ao lado do robô"),
            ("P", "Mostrar ou ocultar a rota"),
            ("R", "Reiniciar a fase"),
            ("Esc", "Abrir ou fechar o menu"),
        )
        for index, (key, action) in enumerate(controls):
            y = 241 + index * 25
            self.write(key, (140, y), self.small, INK)
            self.write(action, (282, y), self.small, SECONDARY)

        self.button(MENU_PLAY, "Continuar" if self.campaign_started else "Jogar",
                    primary=True)
        self.button(MENU_SECONDARY, "Nova partida" if self.campaign_started else "Sair")

    def draw_timer(self):
        minutes, seconds = divmod(ceil(self.remaining), 60)
        color = (255, 132, 104) if self.remaining <= 10 else GOLD
        digits = self.timer_font.render(f"{minutes:02d}:{seconds:02d}", False, color)
        digits = pygame.transform.scale_by(digits, 2)
        self.screen.blit(digits, digits.get_rect(center=(SIZE[0] // 2, ORIGIN[1] // 2)))

    def draw_result(self):
        self.screen.blit(self.shade, (0, 0))
        box = pygame.Rect(122, 146, 476, 264)
        pygame.draw.rect(self.screen, PAPER, box, border_radius=8)
        won = self.phase == "won"
        final = self.level_index == len(LEVELS) - 1
        if won:
            title = "Campanha concluída" if final else "Fase concluída"
            detail = ("Você concluiu os três resgates." if final
                      else f"Próxima fase · {LEVELS[self.level_index + 1].name}")
            action = "Jogar novamente" if final else "Próxima fase"
        else:
            title = "Bateria esgotada"
            count = len(self.sample_cells) - len(self.samples)
            detail = f"Você recolheu {count} de {len(self.sample_cells)} cápsulas."
            action = "Tentar de novo"
        self.write(self.level.name, (162, 181), self.small, SECONDARY)
        self.write(title, (159, 210), self.title, INK)
        self.write(detail, (162, 261), self.body, SECONDARY)
        self.button(RESULT_PRIMARY, action, True)
        self.button(RESULT_MENU, "Menu")

    def draw_map(self):
        self.world.draw(self.screen, ORIGIN)
        base = self.base.rect.inflate(-6, -6)
        pygame.draw.rect(self.screen, (25, 57, 55), base, border_radius=7)
        pygame.draw.rect(self.screen, MINT, base, 2, border_radius=7)
        label = self.small.render("B", True, MINT)
        self.screen.blit(label, label.get_rect(center=base.center))

        if self.show_path:
            Path([self.position, *(cell.rect.center for cell in self.route)]).draw(self.screen)

        hover = self.grid.cell_at(pygame.mouse.get_pos())
        if not self.menu_open and hover is not None and self.phase in ("ready", "playing"):
            color = MINT if hover.value != Cell.BLOCKED or self.can_collect(hover) else GOLD
            if hover in self.samples:
                for neighbor in self.grid.four_adjacent(hover):
                    if neighbor.value != Cell.BLOCKED:
                        pygame.draw.rect(self.screen, (32, 78, 53),
                                         neighbor.rect.inflate(-6, -6), 2, border_radius=4)
            pygame.draw.rect(self.screen, color, hover.rect.inflate(-2, -2), 2, border_radius=4)

        pulse = round(2 * sin(pygame.time.get_ticks() / 220))
        for sample in self.samples:
            x, y = sample.rect.center
            center = (x, y)
            pygame.draw.circle(self.screen, (23, 49, 68), center, 13 + pulse)
            pygame.draw.circle(self.screen, GOLD, center, 11 + pulse, 1)
            pygame.draw.polygon(self.screen, GOLD, [(x, y - 7), (x + 6, y),
                                                   (x, y + 7), (x - 6, y)])

        pygame.draw.circle(self.screen, (14, 31, 37), self.position, 13)
        pygame.draw.circle(self.screen, MINT, self.position, 12, 2)
        pygame.draw.circle(self.screen, TEXT, self.position - (3, 4), 3)
        for bone in self.arm.bones:
            pygame.draw.line(self.screen, (17, 31, 38), bone.start_position,
                             bone.end_position, 8)
            pygame.draw.line(self.screen, (222, 237, 232), bone.start_position,
                             bone.end_position, 4)
            pygame.draw.circle(self.screen, (30, 62, 66), bone.end_position, 4)
            pygame.draw.circle(self.screen, MINT, bone.end_position, 3)

    def draw(self):
        self.screen.fill(BACKGROUND)
        self.draw_map()
        self.draw_timer()
        if self.menu_open:
            self.draw_menu()
        elif self.phase in ("won", "lost"):
            self.draw_result()
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()


def main():
    pygame.init()
    try:
        Game().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
