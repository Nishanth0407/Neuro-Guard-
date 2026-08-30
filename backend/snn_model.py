import torch
import torch.nn as nn
import snntorch as snn
from snntorch import surrogate
from typing import Tuple, Dict, Any, List

class NeuroGuardSNN(nn.Module):
    """
    Lightweight Spiking Neural Network (SNN) for real-time edge intrusion detection.
    
    Architecture:
      Input: [T=5, B, C=1, H=48, W=48]
      Layer 1: Conv2D(1, 8, kernel_size=5, stride=2, padding=2) -> Leaky(beta=0.85, threshold=1.0, reset="subtract")
      Layer 2: MaxPool2D(2, 2) -> Conv2D(8, 16, kernel_size=3, stride=2, padding=1) -> Leaky(beta=0.85, threshold=1.0, reset="subtract")
      Layer 3: Flatten (16*6*6 = 576) -> Linear(576, 3) -> Leaky(beta=0.90, threshold=1.0, reset="zero")
      
    Classes:
      0 = Human
      1 = Animal
      2 = Background
    """
    def __init__(self, beta1: float = 0.85, beta2: float = 0.85, beta_out: float = 0.90):
        super().__init__()
        
        spike_grad = surrogate.fast_sigmoid(slope=25)
        
        # Layer 1
        self.conv1 = nn.Conv2d(in_channels=1, out_channels=8, kernel_size=5, stride=2, padding=2)
        self.lif1 = snn.Leaky(beta=beta1, threshold=1.0, reset_mechanism="subtract", spike_grad=spike_grad)
        
        # Layer 2
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv2 = nn.Conv2d(in_channels=8, out_channels=16, kernel_size=3, stride=2, padding=1)
        self.lif2 = snn.Leaky(beta=beta2, threshold=1.0, reset_mechanism="subtract", spike_grad=spike_grad)
        
        # Output Layer
        self.fc = nn.Linear(576, 3)
        self.lif3 = snn.Leaky(beta=beta_out, threshold=1.0, reset_mechanism="zero", spike_grad=spike_grad)

    def _forward_internal(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, List[float]]:
        # Handle [B, T, C, H, W] input shape if passed
        if x.dim() == 5 and x.size(1) == 5 and x.size(0) != 5:
            # Transpose (B, T, C, H, W) -> (T, B, C, H, W)
            x = x.permute(1, 0, 2, 3, 4)
        elif x.dim() == 4:
            # Handle [T, C, H, W] with implicit B=1 -> [T, 1, C, H, W]
            x = x.unsqueeze(1)
            
        num_steps = x.size(0)
        
        mem1 = self.lif1.init_leaky()
        mem2 = self.lif2.init_leaky()
        mem3 = self.lif3.init_leaky()
        
        spk_rec = []
        mem_rec = []
        l1_potentials_rec = []
        
        for step in range(num_steps):
            x_step = x[step] # [B, 1, 48, 48]
            
            # Layer 1
            cur1 = self.conv1(x_step)
            spk1, mem1 = self.lif1(cur1, mem1)
            
            # Record Layer 1 channel mean potentials for telemetry
            l1_pots = [float(torch.clamp(mem1[0, ch].mean(), 0.0, 1.0).item()) for ch in range(8)]
            l1_potentials_rec.append(l1_pots)
            
            # Layer 2
            cur2 = self.pool(spk1)
            cur2 = self.conv2(cur2)
            spk2, mem2 = self.lif2(cur2, mem2)
            
            # Layer 3
            flat = spk2.view(spk2.size(0), -1) # [B, 576]
            cur3 = self.fc(flat)
            spk3, mem3 = self.lif3(cur3, mem3)
            
            spk_rec.append(spk3)
            mem_rec.append(mem3)
            
        spk_stack = torch.stack(spk_rec, dim=0) # [T, B, 3]
        mem_stack = torch.stack(mem_rec, dim=0) # [T, B, 3]
        spike_counts = spk_stack.sum(dim=0)     # [B, 3]
        
        # Last step Layer 1 potentials
        final_l1_pots = l1_potentials_rec[-1] if l1_potentials_rec else [0.0] * 8
        
        return spk_stack, mem_stack, spike_counts, final_l1_pots

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass over T timesteps.
        Returns: (spk_stack, mem_stack, spike_counts)
        """
        spk_stack, mem_stack, spike_counts, _ = self._forward_internal(x)
        return spk_stack, mem_stack, spike_counts

    def forward_with_telemetry(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, List[float]]:
        """
        Forward pass with actual 8-neuron Layer 1 membrane potentials for live telemetry.
        """
        return self._forward_internal(x)
