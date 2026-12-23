"""F11 입력과 게임 상태 보존 확인. 실제 전체화면 표시는 수동 확인한다."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from entities import Enemy
from main import Game, SPAWN_ENEMY
from settings import BULLET_SPEED, PLAYER_SPEED


class FullscreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = Game()
        pygame.time.set_timer(SPAWN_ENEMY, 0)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.game.reset()
        self.game.on_title = False
        self.game.running = True
        self.game.score = 120
        self.game.lives = 2
        self.game.high_score = 300
        self.game.player.rect.center = (123, 456)
        self.bullet = self.game.player.shoot()
        self.enemy = Enemy()
        self.enemy.rect.topleft = (20, 20)
        self.game.bullets.add(self.bullet)
        self.game.enemies.add(self.enemy)
        self.game.all_sprites.add(self.bullet, self.enemy)
        pygame.event.clear()

    def snapshot(self):
        game = self.game
        return (
            game.score, game.lives, game.high_score,
            game.on_title, game.game_over, game.running, id(game.player),
            tuple((id(sprite), tuple(sprite.rect)) for sprite in game.all_sprites),
            tuple(id(sprite) for sprite in game.bullets),
            tuple(id(sprite) for sprite in game.enemies),
            game.background.ground_y, game.background.clouds_y,
        )

    def press_f11(self):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))
        self.game.handle_events()

    def test_repeated_f11_preserves_state_on_every_screen(self):
        for on_title, game_over in ((True, False), (False, False), (False, True)):
            with self.subTest(on_title=on_title, game_over=game_over):
                self.game.on_title = on_title
                self.game.game_over = game_over
                before = self.snapshot()
                with patch("pygame.display.toggle_fullscreen") as toggle:
                    for _ in range(6):
                        self.press_f11()
                        self.assertEqual(before, self.snapshot())
                    self.assertEqual(toggle.call_count, 6)
                self.game.draw()

    def test_gameplay_continues_after_f11(self):
        with patch("pygame.display.toggle_fullscreen"):
            self.press_f11()
        player_x = self.game.player.rect.x
        bullet_y = self.bullet.rect.y
        enemy_y = self.enemy.rect.y
        keys = {pygame.K_LEFT: False, pygame.K_RIGHT: True}
        with patch("pygame.key.get_pressed", return_value=keys):
            self.game.update()
        self.assertEqual(self.game.player.rect.x, player_x + PLAYER_SPEED)
        self.assertEqual(self.bullet.rect.y, bullet_y - BULLET_SPEED)
        self.assertEqual(self.enemy.rect.y, enemy_y + self.enemy.speed)
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.game.handle_events()
        self.assertEqual(len(self.game.bullets), 2)
        self.assertEqual((self.game.score, self.game.lives), (120, 2))

    def test_failed_switch_preserves_state_and_reports_error(self):
        before = self.snapshot()
        message = io.StringIO()
        with patch("pygame.display.toggle_fullscreen", side_effect=pygame.error("unsupported")):
            with contextlib.redirect_stderr(message):
                self.press_f11()
        self.assertEqual(before, self.snapshot())
        self.assertIn("unsupported", message.getvalue())
        self.game.draw()

    def test_f11_key_release_does_not_switch(self):
        with patch("pygame.display.toggle_fullscreen") as toggle:
            pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_F11))
            self.game.handle_events()
            toggle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
