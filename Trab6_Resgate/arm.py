"""Cadeia de ossos e passadas FABRIK"""

import math

import pygame

Vector = pygame.Vector2


class Bone:
    def __init__(self, start, end, parent=None):
        self.origin = Vector(start)
        self.parent = parent
        direction = Vector(end) - self.origin
        self.length = direction.length()
        self.angle = math.atan2(direction.y, direction.x)

    @property
    def start_position(self):
        return self.parent.end_position if self.parent else self.origin

    @property
    def end_position(self):
        direction = Vector(math.cos(self.angle), math.sin(self.angle))
        return self.start_position + direction * self.length


class FABRIKSolver:
    def __init__(self, end_effector):
        self.bones = []
        bone = end_effector
        while bone is not None:
            self.bones.append(bone)
            bone = bone.parent
        self.bones.reverse()
        self.reach = sum(bone.length for bone in self.bones)

    @staticmethod
    def at_distance(anchor, point, length, fallback):
        direction = point - anchor
        if direction.length_squared() < 1e-12:
            direction = fallback
        return anchor + direction.normalize() * length

    def solve(self, target):
        root = self.bones[0].start_position
        joints = [root] + [bone.end_position for bone in self.bones]
        delta = Vector(target) - root
        if delta.length() >= self.reach:
            direction = delta.normalize()
            for index, bone in enumerate(self.bones):
                joints[index + 1] = joints[index] + direction * bone.length
        else:
            for _ in range(24):
                joints[-1] = Vector(target)
                for index in reversed(range(len(self.bones))):
                    bone = self.bones[index]
                    joints[index] = self.at_distance(
                        joints[index + 1], joints[index], bone.length,
                        Vector(-math.cos(bone.angle), -math.sin(bone.angle)),
                    )
                joints[0] = root
                for index, bone in enumerate(self.bones):
                    joints[index + 1] = self.at_distance(
                        joints[index], joints[index + 1], bone.length,
                        Vector(math.cos(bone.angle), math.sin(bone.angle)),
                    )
                if joints[-1].distance_squared_to(target) < 0.04:
                    break
        for index, bone in enumerate(self.bones):
            direction = joints[index + 1] - joints[index]
            bone.angle = math.atan2(direction.y, direction.x)
