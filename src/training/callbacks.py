"""
Training callbacks for Monday.com RL optimization.
"""

import os
import logging
from typing import Dict, Any, Optional
import numpy as np

from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import Figure

logger = logging.getLogger(__name__)


class MondayTrainingCallback(BaseCallback):
    """
    Custom callback for Monday.com RL training with curriculum learning support.
    """
    
    def __init__(
        self,
        save_freq: int = 10000,
        save_path: str = "models/monday_rl_model",
        eval_freq: int = 5000,
        curriculum_manager: Optional[Any] = None,
        verbose: int = 0
    ):
        super().__init__(verbose)
        
        self.save_freq = save_freq
        self.save_path = save_path
        self.eval_freq = eval_freq
        self.curriculum_manager = curriculum_manager
        
        # Tracking variables
        self.episode_rewards = []
        self.episode_lengths = []
        self.episode_completion_rates = []
        self.episode_workload_balances = []
        
        # Evaluation tracking
        self.last_eval_step = 0
        self.eval_results = []
        
        # Best model tracking
        self.best_mean_reward = -np.inf
        self.best_model_path = None
        
        logger.info(f"Initialized MondayTrainingCallback with save_freq={save_freq}, eval_freq={eval_freq}")
    
    def _init_callback(self) -> None:
        """Initialize callback when training starts."""
        # Create save directory
        if self.save_path is not None:
            os.makedirs(os.path.dirname(self.save_path), exist_ok=True)
        
        # Initialize best model path
        if self.save_path:
            self.best_model_path = f"{self.save_path}_best"
    
    def _on_step(self) -> bool:
        """Called at each training step."""
        # Save model periodically
        if self.save_freq > 0 and self.n_calls % self.save_freq == 0:
            self._save_model()
        
        # Evaluate model periodically
        if self.eval_freq > 0 and (self.n_calls - self.last_eval_step) >= self.eval_freq:
            self._evaluate_model()
            self.last_eval_step = self.n_calls
        
        return True
    
    def _on_rollout_end(self) -> None:
        """Called at the end of each rollout."""
        # Extract episode statistics from info buffer
        if hasattr(self.model, 'ep_info_buffer') and len(self.model.ep_info_buffer) > 0:
            # Get recent episodes
            recent_episodes = list(self.model.ep_info_buffer)[-10:]  # Last 10 episodes
            
            for episode in recent_episodes:
                if 'r' in episode:  # Episode reward
                    self.episode_rewards.append(episode['r'])
                if 'l' in episode:  # Episode length
                    self.episode_lengths.append(episode['l'])
                
                # Extract custom metrics if available
                if 'episode_metrics' in episode:
                    metrics = episode['episode_metrics']
                    if 'completion_rate' in metrics:
                        self.episode_completion_rates.append(metrics['completion_rate'])
                    if 'workload_balance_score' in metrics:
                        self.episode_workload_balances.append(metrics['workload_balance_score'])
            
            # Log statistics
            if self.episode_rewards:
                self._log_episode_statistics()
    
    def _log_episode_statistics(self) -> None:
        """Log episode statistics to tensorboard."""
        if len(self.episode_rewards) >= 10:  # Only log if we have enough data
            # Calculate statistics
            mean_reward = np.mean(self.episode_rewards[-100:])  # Last 100 episodes
            std_reward = np.std(self.episode_rewards[-100:])
            mean_length = np.mean(self.episode_lengths[-100:]) if self.episode_lengths else 0
            
            # Log to tensorboard
            self.logger.record("episode/mean_reward", mean_reward)
            self.logger.record("episode/std_reward", std_reward)
            self.logger.record("episode/mean_length", mean_length)
            
            if self.episode_completion_rates:
                mean_completion = np.mean(self.episode_completion_rates[-100:])
                self.logger.record("episode/mean_completion_rate", mean_completion)
            
            if self.episode_workload_balances:
                mean_balance = np.mean(self.episode_workload_balances[-100:])
                self.logger.record("episode/mean_workload_balance", mean_balance)
            
            # Log curriculum level if available
            if self.curriculum_manager:
                self.logger.record("curriculum/current_level", self.curriculum_manager.current_level)
    
    def _save_model(self) -> None:
        """Save the current model."""
        if self.save_path is None:
            return
        
        path = f"{self.save_path}_step_{self.n_calls}"
        self.model.save(path)
        
        if self.verbose >= 1:
            logger.info(f"Model saved at step {self.n_calls} to {path}")
    
    def _evaluate_model(self) -> None:
        """Evaluate the current model performance."""
        try:
            # Import here to avoid circular imports
            from ..rl_environment import MondayEnv
            
            # Create evaluation environment
            eval_env = MondayEnv(
                simulate=True,
                max_steps=50,
                num_users=8,
                num_boards=3,
                curriculum_level=getattr(self.curriculum_manager, 'current_level', 1) if self.curriculum_manager else 1
            )
            
            # Run evaluation episodes
            n_eval_episodes = 10
            episode_rewards = []
            episode_completion_rates = []
            episode_workload_balances = []
            
            for _ in range(n_eval_episodes):
                obs, _ = eval_env.reset()
                episode_reward = 0
                done = False
                
                while not done:
                    action, _ = self.model.predict(obs, deterministic=True)
                    obs, reward, terminated, truncated, info = eval_env.step(action)
                    done = terminated or truncated
                    episode_reward += reward
                
                episode_rewards.append(episode_reward)
                
                # Extract episode metrics
                metrics = info.get('episode_metrics', {})
                episode_completion_rates.append(metrics.get('completion_rate', 0.0))
                episode_workload_balances.append(metrics.get('workload_balance_score', 0.0))
            
            # Calculate evaluation metrics
            mean_reward = np.mean(episode_rewards)
            std_reward = np.std(episode_rewards)
            mean_completion = np.mean(episode_completion_rates)
            mean_balance = np.mean(episode_workload_balances)
            
            # Log evaluation results
            self.logger.record("eval/mean_reward", mean_reward)
            self.logger.record("eval/std_reward", std_reward)
            self.logger.record("eval/mean_completion_rate", mean_completion)
            self.logger.record("eval/mean_workload_balance", mean_balance)
            
            # Save best model
            if mean_reward > self.best_mean_reward:
                self.best_mean_reward = mean_reward
                if self.best_model_path:
                    self.model.save(self.best_model_path)
                    if self.verbose >= 1:
                        logger.info(f"New best model saved with reward {mean_reward:.2f}")
            
            # Store evaluation results
            eval_result = {
                'step': self.n_calls,
                'mean_reward': mean_reward,
                'std_reward': std_reward,
                'mean_completion_rate': mean_completion,
                'mean_workload_balance': mean_balance
            }
            self.eval_results.append(eval_result)
            
            # Check curriculum advancement
            if self.curriculum_manager:
                performance = {
                    'mean_reward': mean_reward,
                    'mean_completion_rate': mean_completion,
                    'mean_workload_balance': mean_balance
                }
                
                if self.curriculum_manager.should_advance_level(performance):
                    old_level = self.curriculum_manager.current_level
                    new_level = self.curriculum_manager.advance_level()
                    
                    if new_level > old_level:
                        logger.info(f"Curriculum advanced from level {old_level} to {new_level}")
                        self.logger.record("curriculum/level_advanced", new_level)
                        
                        # Update environment curriculum level
                        if hasattr(self.training_env, 'env_method'):
                            self.training_env.env_method('set_curriculum_level', new_level)
            
            eval_env.close()
            
            if self.verbose >= 1:
                logger.info(f"Evaluation at step {self.n_calls}: reward={mean_reward:.2f}±{std_reward:.2f}, "
                          f"completion={mean_completion:.2%}, balance={mean_balance:.2f}")
        
        except Exception as e:
            logger.error(f"Error during model evaluation: {e}")
    
    def _on_training_end(self) -> None:
        """Called when training ends."""
        # Save final model
        if self.save_path:
            final_path = f"{self.save_path}_final"
            self.model.save(final_path)
            logger.info(f"Final model saved to {final_path}")
        
        # Save evaluation results
        if self.eval_results:
            self._save_evaluation_results()
        
        # Log training summary
        if self.episode_rewards:
            total_episodes = len(self.episode_rewards)
            final_mean_reward = np.mean(self.episode_rewards[-100:]) if len(self.episode_rewards) >= 100 else np.mean(self.episode_rewards)
            
            logger.info(f"Training completed: {total_episodes} episodes, final mean reward: {final_mean_reward:.2f}")
    
    def _save_evaluation_results(self) -> None:
        """Save evaluation results to file."""
        import json
        
        if not self.save_path:
            return
        
        results_path = f"{os.path.dirname(self.save_path)}/evaluation_results.json"
        
        try:
            with open(results_path, 'w') as f:
                json.dump(self.eval_results, f, indent=2)
            
            logger.info(f"Evaluation results saved to {results_path}")
        except Exception as e:
            logger.error(f"Error saving evaluation results: {e}")
    
    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Get summary of evaluation results."""
        if not self.eval_results:
            return {"message": "No evaluation results available"}
        
        rewards = [r['mean_reward'] for r in self.eval_results]
        completion_rates = [r['mean_completion_rate'] for r in self.eval_results]
        balance_scores = [r['mean_workload_balance'] for r in self.eval_results]
        
        summary = {
            'num_evaluations': len(self.eval_results),
            'best_reward': max(rewards),
            'final_reward': rewards[-1],
            'reward_improvement': rewards[-1] - rewards[0] if len(rewards) > 1 else 0,
            'best_completion_rate': max(completion_rates),
            'final_completion_rate': completion_rates[-1],
            'best_balance_score': max(balance_scores),
            'final_balance_score': balance_scores[-1],
            'evaluation_steps': [r['step'] for r in self.eval_results]
        }
        
        return summary


class CurriculumCallback(BaseCallback):
    """
    Specialized callback for curriculum learning management.
    """
    
    def __init__(
        self,
        curriculum_manager: Any,
        advancement_check_freq: int = 5000,
        verbose: int = 0
    ):
        super().__init__(verbose)
        
        self.curriculum_manager = curriculum_manager
        self.advancement_check_freq = advancement_check_freq
        self.last_check_step = 0
        
        logger.info(f"Initialized CurriculumCallback with check_freq={advancement_check_freq}")
    
    def _on_step(self) -> bool:
        """Check for curriculum advancement."""
        if (self.n_calls - self.last_check_step) >= self.advancement_check_freq:
            self._check_curriculum_advancement()
            self.last_check_step = self.n_calls
        
        return True
    
    def _check_curriculum_advancement(self) -> None:
        """Check if curriculum should advance based on recent performance."""
        # This would typically be called after evaluation
        # The actual advancement logic is handled in MondayTrainingCallback
        current_level = self.curriculum_manager.current_level
        self.logger.record("curriculum/current_level", current_level)
        
        if self.verbose >= 1:
            logger.info(f"Curriculum check at step {self.n_calls}, current level: {current_level}")


class MetricsCallback(BaseCallback):
    """
    Callback for logging detailed metrics and creating visualizations.
    """
    
    def __init__(
        self,
        log_freq: int = 1000,
        create_plots: bool = True,
        verbose: int = 0
    ):
        super().__init__(verbose)
        
        self.log_freq = log_freq
        self.create_plots = create_plots
        self.metrics_history = []
        
        logger.info(f"Initialized MetricsCallback with log_freq={log_freq}")
    
    def _on_step(self) -> bool:
        """Log detailed metrics."""
        if self.n_calls % self.log_freq == 0:
            self._log_detailed_metrics()
        
        return True
    
    def _log_detailed_metrics(self) -> None:
        """Log detailed training metrics."""
        # Log learning rate
        if hasattr(self.model, 'learning_rate'):
            current_lr = self.model.learning_rate
            if callable(current_lr):
                current_lr = current_lr(1.0)  # Get current learning rate
            self.logger.record("train/learning_rate", current_lr)
        
        # Log policy entropy if available
        if hasattr(self.model, 'logger') and self.model.logger is not None:
            # Extract entropy from model's logger if available
            pass
        
        # Log environment-specific metrics
        if hasattr(self.training_env, 'get_attr'):
            try:
                # Get metrics from first environment
                env_metrics = self.training_env.get_attr('episode_metrics')[0]
                if env_metrics:
                    for key, value in env_metrics.items():
                        self.logger.record(f"env/{key}", value)
            except:
                pass  # Ignore if metrics not available
    
    def _on_training_end(self) -> None:
        """Create final visualizations."""
        if self.create_plots and self.metrics_history:
            self._create_training_plots()
    
    def _create_training_plots(self) -> None:
        """Create training visualization plots."""
        try:
            import matplotlib.pyplot as plt
            
            # Create reward progression plot
            fig, axes = plt.subplots(2, 2, figsize=(12, 8))
            
            # Plot 1: Reward over time
            if 'rewards' in self.metrics_history:
                axes[0, 0].plot(self.metrics_history['rewards'])
                axes[0, 0].set_title('Episode Rewards')
                axes[0, 0].set_xlabel('Episode')
                axes[0, 0].set_ylabel('Reward')
            
            # Plot 2: Completion rate over time
            if 'completion_rates' in self.metrics_history:
                axes[0, 1].plot(self.metrics_history['completion_rates'])
                axes[0, 1].set_title('Completion Rates')
                axes[0, 1].set_xlabel('Episode')
                axes[0, 1].set_ylabel('Completion Rate')
            
            # Plot 3: Workload balance over time
            if 'workload_balances' in self.metrics_history:
                axes[1, 0].plot(self.metrics_history['workload_balances'])
                axes[1, 0].set_title('Workload Balance Scores')
                axes[1, 0].set_xlabel('Episode')
                axes[1, 0].set_ylabel('Balance Score')
            
            # Plot 4: Episode lengths over time
            if 'episode_lengths' in self.metrics_history:
                axes[1, 1].plot(self.metrics_history['episode_lengths'])
                axes[1, 1].set_title('Episode Lengths')
                axes[1, 1].set_xlabel('Episode')
                axes[1, 1].set_ylabel('Steps')
            
            plt.tight_layout()
            
            # Log figure to tensorboard
            self.logger.record("plots/training_metrics", Figure(fig, close=True))
            
            logger.info("Training plots created and logged")
        
        except Exception as e:
            logger.error(f"Error creating training plots: {e}")
