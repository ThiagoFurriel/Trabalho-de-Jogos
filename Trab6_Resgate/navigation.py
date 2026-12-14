"""Grade e desenho de rota feitos com A*."""

from heapq import heappop, heappush

import pygame


class Cell:
    BLOCKED = "X"

    def __init__(self, row, col, size, offset, blocked):
        self.row, self.col = row, col
        self.value = self.BLOCKED if blocked else 1
        self.rect = pygame.Rect(offset[0] + col * size, offset[1] + row * size,
                                size, size)


class Grid:
    def __init__(self, terrain, cell_size, offset):
        self.rows, self.cols = len(terrain), len(terrain[0])
        self.cell_size = cell_size
        self.offset = offset
        self.cells = [
            [Cell(row, col, cell_size, offset, blocked)
             for col, blocked in enumerate(line)]
            for row, line in enumerate(terrain)
        ]

    def get_cell(self, row, col):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.cells[row][col]
        return None

    def cell_at(self, pos):
        x, y = pos
        return self.get_cell((y - self.offset[1]) // self.cell_size,
                             (x - self.offset[0]) // self.cell_size)

    def four_adjacent(self, cell):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            neighbor = self.get_cell(cell.row + dr, cell.col + dc)
            if neighbor is not None:
                yield neighbor


class Path:
    def __init__(self, points):
        self.points = points

    def draw(self, surface):
        if len(self.points) < 2:
            return
        color = (143, 244, 217)
        pygame.draw.lines(surface, (24, 70, 66), False, self.points, 5)
        pygame.draw.lines(surface, color, False, self.points, 2)
        for point in self.points[1:]:
            pygame.draw.circle(surface, (24, 70, 66), point, 4)
            pygame.draw.circle(surface, color, point, 2)


def astar(grid, start, goal):
    """Devolve as células da rota, sem a origem, ou None se não houver rota."""
    if goal.value == Cell.BLOCKED:
        return None

    def heuristic(cell):
        return abs(cell.row - goal.row) + abs(cell.col - goal.col)

    frontier = [(heuristic(start), 0, start.row, start.col)]
    cost = {start: 0}
    previous = {}

    while frontier:
        _, distance, row, col = heappop(frontier)
        current = grid.get_cell(row, col)
        if distance != cost[current]:
            continue
        if current is goal:
            route = []
            while current is not start:
                route.append(current)
                current = previous[current]
            return route[::-1]

        next_distance = distance + 1
        for neighbor in grid.four_adjacent(current):
            if neighbor.value == Cell.BLOCKED or next_distance >= cost.get(neighbor, float("inf")):
                continue
            cost[neighbor] = next_distance
            previous[neighbor] = current
            heappush(frontier, (next_distance + heuristic(neighbor), next_distance,
                                neighbor.row, neighbor.col))
    return None
