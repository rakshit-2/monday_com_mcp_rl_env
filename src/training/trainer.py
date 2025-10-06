"""
Main training module for Monday.com RL optimization.
"""

import os
import logging
from typing import Dict, Any, Optional, Callable
from datetime import datetime
import numpy as np
import torch

from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import VecNormalize
from stable_baselines3.common.callbacks import CallbackList

from ..rl_environment import MondayEnv
from .curriculum import CurriculumManager
from .callbacks import MondayTrainingCallback

logger = logging.getLogger(__name__)


class MondayRLTrainer:
    """
    Main trainer for Monday.com RL optimization with curriculum learning.
    """
    
    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        model_save_path: str = "models/monday_rl_model",
        log_dir: str = "logs/training"
    ):
        self.config = config or self._get_default_config()
        self.model_save_path = model_save_path
        self.log_dir = log_dir
        
        # Create directories
        os.makedirs(os.path.dirname(model_save_path), exist_ok=True)
        os.makedirs(log_dir, exist_ok=True)
        
        # Initialize components
        self.env = None
        self.model = None
        self.curriculum_manager = CurriculumManager()
        self.training_callback = None
        
        # Training state
        self.current_curriculum_level = 1
        self.total_timesteps_trained = 0
        self.training_history = []
        
        logger.info(f"Initialized MondayRLTrainer with config: {self.config}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default training configuration."""
        return {
            # Environment settings
            'n_envs': 4,
            'max_steps': 50,
            'num_users': 8,
            'num_boards': 3,
            
            # PPO settings
            'learning_rate': 3e-4,
            'n_steps': 2048,
            'batch_size': 64,
            'n_epochs': 10,
            'gamma': 0.99,
            'gae_lambda': 0.95,
            'clip_range': 0.2,
            'ent_coef': 0.01,
            'vf_coef': 0.5,
            'max_grad_norm': 0.5,
            
            # Training settings
            'total_timesteps': 100000,
            'curriculum_steps': 10,
            'save_freq': 10000,
            'eval_freq': 5000,
            'verbose': 1,
            
            # Curriculum settings
            'curriculum_threshold': 0.7,  # Performance threshold to advance
            'curriculum_patience': 3,     # Episodes to wait before advancing
            'max_curriculum_level': 10
        }
    
    def setup_environment(self) -> None:
        """Setup the training environment."""
        def make_env(curriculum_level: int = 1):
            def _init():
                return MondayEnv(
                    simulate=True,
                    max_steps=self.config['max_steps'],
                    num_users=self.config['num_users'],
                    num_boards=self.config['num_boards'],
                    curriculum_level=curriculum_level
                )
            return _init
        
        # Create vectorized environment
        self.env = make_vec_env(
            make_env(self.current_curriculum_level),
            n_envs=self.config['n_envs']
        )
        
        # Add normalization wrapper
        self.env = VecNormalize(
            self.env,
            norm_obs=True,
            norm_reward=True,
            clip_obs=10.0
        )
        
        logger.info(f"Setup environment with {self.config['n_envs']} parallel environments")
    
    def setup_model(self) -> None:
        """Setup the PPO model."""
        if self.env is None:
            raise ValueError("Environment must be setup before model")
        
        # PPO policy configuration
        policy_kwargs = {
            'net_arch': [dict(pi=[256, 256], vf=[256, 256])],
            'activation_fn': torch.nn.ReLU
        }
        
        self.model = PPO(
            policy='MlpPolicy',
            env=self.env,
            learning_rate=self.config['learning_rate'],
            n_steps=self.config['n_steps'],
            batch_size=self.config['batch_size'],
            n_epochs=self.config['n_epochs'],
            gamma=self.config['gamma'],
            gae_lambda=self.config['gae_lambda'],
            clip_range=self.config['clip_range'],
            ent_coef=self.config['ent_coef'],
            vf_coef=self.config['vf_coef'],
            max_grad_norm=self.config['max_grad_norm'],
            policy_kwargs=policy_kwargs,
            verbose=self.config['verbose'],
            tensorboard_log=self.log_dir
        )
        
        logger.info("Setup PPO model with curriculum learning")
    
    def setup_callbacks(self) -> None:
        """Setup training callbacks."""
        self.training_callback = MondayTrainingCallback(
            save_freq=self.config['save_freq'],
            save_path=self.model_save_path,
            eval_freq=self.config['eval_freq'],
            curriculum_manager=self.curriculum_manager,
            verbose=self.config['verbose']
        )
        
        logger.info("Setup training callbacks")
    
    def train(self) -> None:
        """Run the complete training process with curriculum learning."""
        logger.info("Starting Monday.com RL training with curriculum learning")
        
        # Setup components
        self.setup_environment()
        self.setup_model()
        self.setup_callbacks()
        
        # Training loop with curriculum progression
        timesteps_per_curriculum = self.config['total_timesteps'] // self.config['curriculum_steps']
        
        for curriculum_step in range(self.config['curriculum_steps']):
            self.current_curriculum_level = min(
                curriculum_step + 1,
                self.config['max_curriculum_level']
            )
            
            logger.info(f"Training curriculum level {self.current_curriculum_level}")
            
            # Update environment curriculum level
            self._update_environment_curriculum()
            
            # Train for this curriculum level
            self.model.learn(
                total_timesteps=timesteps_per_curriculum,
                callback=self.training_callback,
                tb_log_name=f"curriculum_level_{self.current_curriculum_level}",
                reset_num_timesteps=False
            )
            
            self.total_timesteps_trained += timesteps_per_curriculum
            
            # Evaluate performance at this level
            performance = self._evaluate_current_performance()
            
            # Record training history
            self.training_history.append({
                'curriculum_level': self.current_curriculum_level,
                'timesteps': self.total_timesteps_trained,
                'performance': performance,
                'timestamp': datetime.now().isoformat()
            })
            
            logger.info(f"Curriculum level {self.current_curriculum_level} performance: {performance}")
            
            # Save intermediate model
            self._save_model(f"{self.model_save_path}_level_{self.current_curriculum_level}")
        
        # Final model save
        self._save_model(self.model_save_path)
        self._save_training_history()
        
        logger.info("Training completed successfully")
    
    def _update_environment_curriculum(self) -> None:
        """Update the curriculum level in all environments."""
        if hasattr(self.env, 'env_method'):
            self.env.env_method('set_curriculum_level', self.current_curriculum_level)
        
        logger.info(f"Updated environment curriculum to level {self.current_curriculum_level}")
    
    def _evaluate_current_performance(self, n_eval_episodes: int = 10) -> Dict[str, float]:
        """Evaluate current model performance."""
        # Create evaluation environment
        eval_env = MondayEnv(
            simulate=True,
            max_steps=self.config['max_steps'],
            num_users=self.config['num_users'],
            num_boards=self.config['num_boards'],
            curriculum_level=self.current_curriculum_level
        )
        
        episode_rewards = []
        episode_lengths = []
        completion_rates = []
        workload_balances = []
        
        for _ in range(n_eval_episodes):
            obs, _ = eval_env.reset()
            episode_reward = 0
            episode_length = 0
            done = False
            
            while not done:
                action, _ = self.model.predict(obs, deterministic=True)
                obs, reward, terminated, truncated, info = eval_env.step(action)
                done = terminated or truncated
                episode_reward += reward
                episode_length += 1
            
            episode_rewards.append(episode_reward)
            episode_lengths.append(episode_length)
            
            # Extract episode metrics
            metrics = info.get('episode_metrics', {})
            completion_rates.append(metrics.get('completion_rate', 0.0))
            workload_balances.append(metrics.get('workload_balance_score', 0.0))
        
        performance = {
            'mean_reward': np.mean(episode_rewards),
            'std_reward': np.std(episode_rewards),
            'mean_length': np.mean(episode_lengths),
            'mean_completion_rate': np.mean(completion_rates),
            'mean_workload_balance': np.mean(workload_balances)
        }
        
        eval_env.close()
        return performance
    
    def _save_model(self, path: str) -> None:
        """Save the trained model."""
        self.model.save(path)
        
        # Also save the normalization statistics
        if hasattr(self.env, 'save'):
            self.env.save(f"{path}_vecnormalize.pkl")
        
        logger.info(f"Model saved to {path}")
    
    def _save_training_history(self) -> None:
        """Save training history to file."""
        import json
        
        history_path = f"{self.log_dir}/training_history.json"
        with open(history_path, 'w') as f:
            json.dump(self.training_history, f, indent=2)
        
        logger.info(f"Training history saved to {history_path}")
    
    def load_model(self, path: str) -> None:
        """Load a pre-trained model."""
        if not os.path.exists(f"{path}.zip"):
            raise FileNotFoundError(f"Model file not found: {path}.zip")
        
        # Setup environment first
        if self.env is None:
            self.setup_environment()
        
        self.model = PPO.load(path, env=self.env)
        
        # Load normalization statistics if available
        norm_path = f"{path}_vecnormalize.pkl"
        if os.path.exists(norm_path):
            self.env = VecNormalize.load(norm_path, self.env)
        
        logger.info(f"Model loaded from {path}")
    
    def evaluate(self, n_episodes: int = 100) -> Dict[str, Any]:
        """Evaluate the trained model."""
        if self.model is None:
            raise ValueError("Model must be loaded or trained before evaluation")
        
        logger.info(f"Evaluating model over {n_episodes} episodes")
        
        results = {}
        
        # Evaluate at different curriculum levels
        for level in range(1, min(6, self.config['max_curriculum_level'] + 1)):
            level_performance = self._evaluate_at_level(level, n_episodes // 5)
            results[f'level_{level}'] = level_performance
        
        # Overall statistics
        all_rewards = []
        all_completion_rates = []
        all_workload_balances = []
        
        for level_results in results.values():
            all_rewards.extend(level_results['episode_rewards'])
            all_completion_rates.extend(level_results['completion_rates'])
            all_workload_balances.extend(level_results['workload_balances'])
        
        results['overall'] = {
            'mean_reward': np.mean(all_rewards),
            'std_reward': np.std(all_rewards),
            'mean_completion_rate': np.mean(all_completion_rates),
            'mean_workload_balance': np.mean(all_workload_balances),
            'total_episodes': len(all_rewards)
        }
        
        logger.info(f"Evaluation completed. Overall mean reward: {results['overall']['mean_reward']:.2f}")
        
        return results
    
    def _evaluate_at_level(self, level: int, n_episodes: int) -> Dict[str, Any]:
        """Evaluate model at a specific curriculum level."""
        eval_env = MondayEnv(
            simulate=True,
            max_steps=self.config['max_steps'],
            num_users=self.config['num_users'],
            num_boards=self.config['num_boards'],
            curriculum_level=level
        )
        
        episode_rewards = []
        completion_rates = []
        workload_balances = []
        action_distributions = []
        
        for _ in range(n_episodes):
            obs, _ = eval_env.reset()
            episode_reward = 0
            episode_actions = []
            done = False
            
            while not done:
                action, _ = self.model.predict(obs, deterministic=True)
                episode_actions.append(action.tolist())
                obs, reward, terminated, truncated, info = eval_env.step(action)
                done = terminated or truncated
                episode_reward += reward
            
            episode_rewards.append(episode_reward)
            action_distributions.append(episode_actions)
            
            # Extract episode metrics
            metrics = info.get('episode_metrics', {})
            completion_rates.append(metrics.get('completion_rate', 0.0))
            workload_balances.append(metrics.get('workload_balance_score', 0.0))
        
        eval_env.close()
        
        return {
            'episode_rewards': episode_rewards,
            'completion_rates': completion_rates,
            'workload_balances': workload_balances,
            'action_distributions': action_distributions,
            'mean_reward': np.mean(episode_rewards),
            'std_reward': np.std(episode_rewards),
            'mean_completion_rate': np.mean(completion_rates),
            'mean_workload_balance': np.mean(workload_balances)
        }
    
    def get_training_stats(self) -> Dict[str, Any]:
        """Get comprehensive training statistics."""
        if not self.training_history:
            return {"message": "No training history available"}
        
        stats = {
            'total_timesteps': self.total_timesteps_trained,
            'curriculum_levels_completed': len(self.training_history),
            'max_curriculum_level': max(h['curriculum_level'] for h in self.training_history),
            'training_duration': self._calculate_training_duration(),
            'performance_progression': [
                {
                    'level': h['curriculum_level'],
                    'reward': h['performance']['mean_reward'],
                    'completion_rate': h['performance']['mean_completion_rate']
                }
                for h in self.training_history
            ]
        }
        
        return stats
    
    def _calculate_training_duration(self) -> str:
        """Calculate total training duration."""
        if len(self.training_history) < 2:
            return "Unknown"
        
        start_time = datetime.fromisoformat(self.training_history[0]['timestamp'])
        end_time = datetime.fromisoformat(self.training_history[-1]['timestamp'])
        duration = end_time - start_time
        
        return str(duration)
