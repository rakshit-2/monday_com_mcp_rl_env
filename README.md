# Monday.com RL Environment 🚀

A comprehensive **Reinforcement Learning (RL) environment** for optimizing Monday.com project management workflows with Claude AI integration.

## 🎯 Quick Overview

This project combines cutting-edge RL algorithms with Monday.com project management to create an intelligent system that:
- **Trains RL models** to optimize task assignments and resource allocation
- **Enables Claude AI to learn** project management through reward-based feedback
- **Provides real-time optimization** for complex project scenarios
- **Benchmarks model accuracy** across multiple performance metrics

## 🚀 Quick Start

### **1. Setup Environment**
```bash
# Clone and setup
git clone <repository>
cd monday_com
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings
```

### **2. Run Basic Test**
```bash
# Test the system
python test_system.py

# Test MCP server
python test_complete_monday_mcp.py
```

### **3. Start Claude Learning**
```bash
# Interactive learning session
python claude_rl_learning_system.py
# Choose option 1: Run Interactive Learning Session
```

### **4. Start MCP Server for Claude**
```bash
# Start MCP server
python -m src.mcp_server.mcp_protocol_server
```

## 📚 Documentation

### **📖 Complete Documentation**
- **[PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md)** - Complete technical documentation
- **[CLAUDE_RL_LEARNING_GUIDE.md](CLAUDE_RL_LEARNING_GUIDE.md)** - Claude learning system guide
- **[CLAUDE_SETUP.md](CLAUDE_SETUP.md)** - Claude integration setup

### **🎯 Key Features**

#### **RL Environment**
- **Gym-compatible environment** for Monday.com project management
- **Realistic project scenarios** with tasks, team members, and constraints
- **Advanced reward functions** for optimization metrics

#### **Claude AI Integration**
- **5 progressive difficulty levels** for learning
- **Reward-based feedback system** with detailed scoring
- **MCP protocol integration** for seamless AI interaction
- **Benchmark tracking** for performance monitoring

#### **Model Training**
- **PPO and A2C algorithms** for policy optimization
- **Comprehensive testing framework** with accuracy metrics
- **Continuous monitoring** and performance tracking

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Claude AI     │◄──►│  MCP Protocol   │◄──►│ RL Environment  │
│   (Learning)    │    │   (Interface)   │    │  (Training)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Project Mgmt    │    │ Monday.com API  │    │ Deep RL Models  │
│ Decision Making │    │   Simulation    │    │   (PPO/A2C)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🎓 Claude Learning System

### **Learning Levels**
1. **Level 1**: Basic Project Setup (5 tasks, 3 members)
2. **Level 2**: Multi-Feature Development (8 tasks, 4 members)
3. **Level 3**: Complex Product Launch (12 tasks, 6 members)
4. **Level 4**: Enterprise Migration (15 tasks, 8 members)
5. **Level 5**: Multi-Product Launch (Master level)

### **Reward System**
- **Resource Allocation** (20%): Task distribution efficiency
- **Timeline Optimization** (25%): Realistic project timelines
- **Conflict Resolution** (30%): Problem identification and solving
- **Risk Management** (15%): Proactive risk mitigation
- **Communication** (10%): Stakeholder management

## 🤖 Models and Algorithms

### **Primary RL Models**
- **PPO (Proximal Policy Optimization)**: Main policy learning algorithm
- **A2C (Advantage Actor-Critic)**: Alternative approach for faster training
- **DQN (Deep Q-Network)**: Optional value-based learning

### **Accuracy Targets**
- **Task Assignment Accuracy**: >85%
- **Timeline Prediction MAPE**: <15%
- **Resource Utilization**: 80-90% optimal range
- **Conflict Resolution Rate**: >90%

## 📊 Performance Metrics

### **Model Performance**
- **Training convergence time**
- **Sample efficiency**
- **Generalization to unseen scenarios**
- **Inference speed (<100ms)**

### **Claude Learning Progress**
- **Level advancement rate**
- **Decision quality scores (0-100)**
- **Learning velocity**
- **Consistency across scenarios**

## 🛠️ Key Files

### **Core System**
- `src/rl_environment/monday_env.py` - Main RL environment
- `src/monday_api/simulator.py` - Monday.com API simulation
- `src/mcp_server/complete_monday_server.py` - MCP server
- `src/training/trainer.py` - Model training

### **Claude Integration**
- `claude_rl_learning_system.py` - RL learning system for Claude
- `claude_mcp_integration.py` - MCP tool integration
- `hard_challenge_scenario.py` - Complex scenario testing

### **Testing and Monitoring**
- `test_complete_monday_mcp.py` - Comprehensive MCP testing
- `test_system.py` - System integration testing
- `run_continuous_monitoring.py` - Continuous monitoring
- `view_logs.py` - Log monitoring

## 🚀 Usage Examples

### **Train RL Model**
```bash
# Train PPO model
python train_model.py --algorithm ppo --episodes 10000

# Train A2C model
python train_model.py --algorithm a2c --episodes 5000
```

### **Run Hard Challenge Scenario**
```bash
# Execute complex scenario
python hard_challenge_scenario.py
```

### **Start Continuous Monitoring**
```bash
# Monitor system performance
python run_continuous_monitoring.py both
```

### **Claude Learning Commands**
```bash
# For Claude to use:
"Run the Claude RL Learning System to help me learn project management"
"Present me with a Level 3 project management scenario"
"Evaluate my project management decision using the RL reward system"
```

## 📈 Success Metrics

### **Technical Success**
- ✅ Model accuracy >85% on complex scenarios
- ✅ System reliability 99.9% uptime
- ✅ Inference speed <100ms
- ✅ Scalability for 1000+ concurrent users

### **Learning Success**
- ✅ Claude progression through all 5 levels
- ✅ Decision quality >80% average score
- ✅ Measurable improvement over time
- ✅ Skill transfer to new scenarios

## 🔧 Development

### **Environment Setup**
```bash
# Install dependencies
pip install -r requirements.txt

# Key dependencies:
# - stable-baselines3 (RL algorithms)
# - gymnasium (RL environment)
# - numpy, pandas (data processing)
# - requests (API simulation)
```

### **Configuration**
```bash
# .env configuration
MONDAY_API_TOKEN=your_token_here
RL_MODEL_PATH=models/monday_rl_model
SIMULATION_MODE=true
LOG_LEVEL=INFO
```

### **Testing**
```bash
# Run all tests
python -m pytest tests/

# Test specific components
python test_complete_monday_mcp.py
python test_system.py
```

## 🐳 Docker Deployment

```bash
# Build and run with Docker
docker-compose up -d

# View logs
docker-compose logs -f
```

## 📊 Monitoring and Logs

### **Log Files**
- `logs/mcp_server.log` - MCP server operations
- `logs/monday_mcp_server.log` - Monday.com MCP operations
- `logs/continuous_test.log` - Continuous testing results

### **Monitoring Commands**
```bash
# View real-time logs
python view_logs.py

# Monitor continuous testing
python run_continuous_monitoring.py monitor
```

## 🎯 Use Cases

### **For Developers**
- Train custom RL models for project optimization
- Integrate with existing Monday.com workflows
- Benchmark model performance on realistic scenarios

### **For Project Managers**
- Get AI-powered task assignment recommendations
- Optimize resource allocation automatically
- Predict project timelines with high accuracy

### **For AI Researchers**
- Study RL applications in project management
- Experiment with multi-agent coordination
- Develop new reward functions for optimization

## 🤝 Contributing

1. **Fork the repository**
2. **Create feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit changes** (`git commit -m 'Add amazing feature'`)
4. **Push to branch** (`git push origin feature/amazing-feature`)
5. **Open Pull Request**

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **OpenAI** for Claude AI integration capabilities
- **Stable Baselines3** for RL algorithm implementations
- **Monday.com** for project management inspiration
- **Gymnasium** for RL environment standards

## 📞 Support

- **Documentation**: See [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md)
- **Claude Guide**: See [CLAUDE_RL_LEARNING_GUIDE.md](CLAUDE_RL_LEARNING_GUIDE.md)
- **Issues**: Open GitHub issues for bugs and feature requests
- **Discussions**: Use GitHub discussions for questions

---

**🎉 Ready to optimize your project management with AI? Start with the Quick Start guide above!**
