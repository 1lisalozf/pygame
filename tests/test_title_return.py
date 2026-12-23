"""T 키 복귀와 새 게임 시작의 상태 전이를 확인한다."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from entities import Enemy
from main import Game, SPAWN_ENEMY, load_high_score
from settings import START_LIVES


class TitleReturnTests(unittest.TestCase):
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
        self.game.high_score = 0
        pygame.event.clear()

    def press(self, key):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.game.handle_events()

    def test_game_over_title_start_cycle_preserves_saved_high_score(self):
        game = self.game
        with tempfile.TemporaryDirectory() as directory:
            with patch("main.HIGHSCORE_FILE", str(Path(directory) / "highscore.txt")):
                expected_high_score = 0
                for score in (120, 80, 180):
                    with self.subTest(score=score):
                        game.score, game.lives = score, 0
                        enemy, bullet = Enemy(), game.player.shoot()
                        game.enemies.add(enemy)
                        game.bullets.add(bullet)
                        game.all_sprites.add(enemy, bullet)
                        game.end_game()
                        expected_high_score = max(expected_high_score, score)

                        self.press(pygame.K_t)
                        self.assertTrue(game.on_title)
                        self.assertFalse(game.game_over)
                        self.assertEqual((game.score, game.lives), (0, START_LIVES))
                        self.assertEqual((len(game.enemies), len(game.bullets)), (0, 0))
                        self.assertEqual(list(game.all_sprites), [game.player])
                        self.assertEqual(game.high_score, expected_high_score)
                        self.assertEqual(load_high_score(), expected_high_score)
                        with patch.object(game.all_sprites, "draw") as draw_sprites:
                            game.draw()
                            draw_sprites.assert_not_called()
                        game.update()
                        pygame.event.post(pygame.event.Event(SPAWN_ENEMY))
                        game.handle_events()
                        self.assertEqual((len(game.enemies), len(game.bullets)), (0, 0))

                        self.press(pygame.K_SPACE)
                        self.assertFalse(game.on_title)
                        self.assertFalse(game.game_over)
                        self.assertEqual((game.score, game.lives), (0, START_LIVES))
                        self.assertEqual((len(game.enemies), len(game.bullets)), (0, 0))
                        self.assertEqual(game.high_score, expected_high_score)
                        self.assertEqual(load_high_score(), expected_high_score)

    def test_t_during_play_does_not_reset_or_return_to_title(self):
        game = self.game
        game.score, game.lives, game.high_score = 120, 2, 300
        player = game.player
        player.rect.x = 50
        self.press(pygame.K_t)
        self.assertFalse(game.on_title)
        self.assertFalse(game.game_over)
        self.assertEqual((game.score, game.lives, game.high_score), (120, 2, 300))
        self.assertIs(game.player, player)
        self.assertEqual(player.rect.x, 50)


if __name__ == "__main__":
    unittest.main()
