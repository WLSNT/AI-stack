import { useState } from 'react';
import './SettingsModal.css';

export default function SettingsModal({ isOpen, onClose, config, onSave }) {
    const [managerModel, setManagerModel] = useState(config.manager_model);
    const [employeeModel, setEmployeeModel] = useState(config.employee_model);
    const [prompterModel, setPrompterModel] = useState(config.prompter_model ?? 'GPT-5-mini');
    const [managerThinkingBudget, setManagerThinkingBudget] = useState(config.manager_thinking_budget ?? 500);
    const [employeeThinkingBudget, setEmployeeThinkingBudget] = useState(config.employee_thinking_budget ?? 500);
    const [prompterThinkingBudget, setPrompterThinkingBudget] = useState(config.prompter_thinking_budget ?? 500);
    const [maxIterations, setMaxIterations] = useState(config.max_iterations ?? 2);

    const handleSave = () => {
        onSave({
            manager_model: managerModel,
            employee_model: employeeModel,
            prompter_model: prompterModel,
            manager_thinking_budget: parseInt(managerThinkingBudget),
            employee_thinking_budget: parseInt(employeeThinkingBudget),
            prompter_thinking_budget: parseInt(prompterThinkingBudget),
            max_iterations: parseInt(maxIterations)
        });
        onClose();
    };

    if (!isOpen) return null;

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content glass" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                    <h2>Teamly Configuration</h2>
                    <button className="close-btn" onClick={onClose}>×</button>
                </div>

                <div className="modal-body">
                    <div className="form-group">
                        <label>Manager Model</label>
                        <select value={managerModel} onChange={(e) => setManagerModel(e.target.value)}>
                            <option value="GPT-5.1">GPT-5.1 (Recommended)</option>
                            <option value="GPT-5-Pro">GPT-5 Pro</option>
                            <option value="GPT-4o">GPT-4o</option>
                            <option value="GPT-4o-mini">GPT-4o-mini</option>
                            <option value="Claude-3.5-Sonnet">Claude 3.5 Sonnet</option>
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Employee Model</label>
                        <select value={employeeModel} onChange={(e) => setEmployeeModel(e.target.value)}>
                            <option value="Claude-Sonnet-4-Search">Claude Sonnet 4 Search (Recommended)</option>
                            <option value="Claude-3.5-Sonnet">Claude 3.5 Sonnet</option>
                            <option value="GPT-4o">GPT-4o</option>
                            <option value="GPT-4o-mini">GPT-4o-mini</option>
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Prompter Model</label>
                        <select value={prompterModel} onChange={(e) => setPrompterModel(e.target.value)}>
                            <option value="GPT-5-mini">GPT-5-mini (Recommended)</option>
                            <option value="GPT-5.1">GPT-5.1</option>
                            <option value="GPT-5-Pro">GPT-5 Pro</option>
                            <option value="GPT-4o">GPT-4o</option>
                            <option value="GPT-4o-mini">GPT-4o-mini</option>
                            <option value="Claude-3.5-Sonnet">Claude 3.5 Sonnet</option>
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Manager Thinking Budget (tokens)</label>
                        <input
                            type="number"
                            value={managerThinkingBudget}
                            onChange={(e) => setManagerThinkingBudget(e.target.value)}
                            min="0"
                            max="10000"
                            placeholder="0 = unlimited"
                        />
                        <small>Default: 500 tokens</small>
                    </div>

                    <div className="form-group">
                        <label>Employee Thinking Budget (tokens)</label>
                        <input
                            type="number"
                            value={employeeThinkingBudget}
                            onChange={(e) => setEmployeeThinkingBudget(e.target.value)}
                            min="0"
                            max="10000"
                            placeholder="0 = unlimited"
                        />
                        <small>Default: 500 tokens</small>
                    </div>

                    <div className="form-group">
                        <label>Prompter Thinking Budget (tokens)</label>
                        <input
                            type="number"
                            value={prompterThinkingBudget}
                            onChange={(e) => setPrompterThinkingBudget(e.target.value)}
                            min="0"
                            max="10000"
                            placeholder="0 = unlimited"
                        />
                        <small>Default: 500 tokens</small>
                    </div>

                    <div className="form-group">
                        <label>Max Clarification Rounds</label>
                        <input
                            type="number"
                            value={maxIterations}
                            onChange={(e) => setMaxIterations(e.target.value)}
                            min="0"
                            max="10"
                            placeholder="Number of rounds"
                        />
                        <small>Default: 2 rounds (0 = no clarification)</small>
                    </div>
                </div>

                <div className="modal-footer">
                    <button className="btn-secondary" onClick={onClose}>Cancel</button>
                    <button className="btn-primary" onClick={handleSave}>Save Configuration</button>
                </div>
            </div>
        </div>
    );
}
