import os
import sys
import random
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from snn_model import NeuroGuardSNN

def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

class SyntheticMotionDataset(Dataset):
    """
    Deterministic Synthetic Spatio-Temporal Motion Dataset for Edge SNN Intrusion Detection.
    Classes:
      0: Human (Vertical aspect ratio, upper body + torso motion profile)
      1: Animal (Horizontal aspect ratio, low ground-clearance quadruped motion)
      2: Background (Sensor noise, subtle flicker, empty scene)
    """
    def __init__(self, num_samples_per_class: int = 400, timesteps: int = 5, seed: int = 42):
        super().__init__()
        self.timesteps = timesteps
        self.samples = []
        self.labels = []
        
        rng = np.random.RandomState(seed)
        
        # 1. Generate Class 0: Human
        for _ in range(num_samples_per_class):
            seq = self._generate_human_sequence(rng)
            self.samples.append(seq)
            self.labels.append(0)
            
        # 2. Generate Class 1: Animal
        for _ in range(num_samples_per_class):
            seq = self._generate_animal_sequence(rng)
            self.samples.append(seq)
            self.labels.append(1)
            
        # 3. Generate Class 2: Background
        for _ in range(num_samples_per_class):
            seq = self._generate_background_sequence(rng)
            self.samples.append(seq)
            self.labels.append(2)
            
        self.samples = np.array(self.samples, dtype=np.float32)
        self.labels = np.array(self.labels, dtype=np.int64)

    def _generate_human_sequence(self, rng: np.random.RandomState) -> np.ndarray:
        seq = np.zeros((self.timesteps, 1, 48, 48), dtype=np.float32)
        h = rng.randint(22, 34)
        w = rng.randint(10, 16)
        start_x = rng.randint(5, 48 - w - 6)
        start_y = rng.randint(4, 48 - h - 4)
        
        vx = rng.uniform(-1.5, 1.5)
        vy = rng.uniform(-0.6, 0.6)
        
        for t in range(self.timesteps):
            cx = int(np.clip(start_x + vx * t, 2, 48 - w - 2))
            cy = int(np.clip(start_y + vy * t, 2, 48 - h - 2))
            
            # Head (upper square/oval)
            head_size = max(4, w // 2)
            head_x = cx + (w - head_size) // 2
            seq[t, 0, cy:cy+head_size, head_x:head_x+head_size] = 1.0
            
            # Torso & Legs (vertical rect)
            torso_top = cy + head_size
            torso_bottom = min(48, cy + h)
            seq[t, 0, torso_top:torso_bottom, cx:cx+w] = 1.0
            
            # Small random edge noise
            noise = rng.uniform(0.0, 0.15, size=(48, 48)) * (seq[t, 0] > 0)
            seq[t, 0] = np.clip(seq[t, 0] + noise, 0.0, 1.0)
            
        return seq

    def _generate_animal_sequence(self, rng: np.random.RandomState) -> np.ndarray:
        seq = np.zeros((self.timesteps, 1, 48, 48), dtype=np.float32)
        h = rng.randint(8, 15)
        w = rng.randint(18, 28)
        start_x = rng.randint(4, 48 - w - 5)
        start_y = rng.randint(22, 48 - h - 4)
        
        vx = rng.uniform(-2.5, 2.5)
        vy = rng.uniform(-0.5, 0.5)
        
        for t in range(self.timesteps):
            cx = int(np.clip(start_x + vx * t, 2, 48 - w - 2))
            cy = int(np.clip(start_y + vy * t, 18, 48 - h - 2))
            
            # Body (horizontal rect)
            body_h = max(4, int(h * 0.6))
            seq[t, 0, cy:cy+body_h, cx:cx+w] = 1.0
            
            # 4 Legs (bottom pillars)
            leg_h = h - body_h
            leg_top = cy + body_h
            leg_bot = min(48, leg_top + leg_h)
            for leg_idx in [0, 1, 2, 3]:
                lx = int(cx + (leg_idx / 3.0) * (w - 2))
                if 0 <= lx < 47:
                    seq[t, 0, leg_top:leg_bot, lx:lx+2] = 1.0
                    
            noise = rng.uniform(0.0, 0.15, size=(48, 48)) * (seq[t, 0] > 0)
            seq[t, 0] = np.clip(seq[t, 0] + noise, 0.0, 1.0)
            
        return seq

    def _generate_background_sequence(self, rng: np.random.RandomState) -> np.ndarray:
        seq = np.zeros((self.timesteps, 1, 48, 48), dtype=np.float32)
        for t in range(self.timesteps):
            noise_mask = rng.rand(48, 48) < 0.008
            seq[t, 0, noise_mask] = rng.uniform(0.1, 0.5, size=np.sum(noise_mask))
        return seq

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return torch.from_numpy(self.samples[idx]), torch.tensor(self.labels[idx], dtype=torch.long)

def train_snn(
    epochs: int = 15,
    batch_size: int = 32,
    lr: float = 3e-3,
    save_path: str = None
):
    if save_path is None:
        save_path = str(backend_dir / "models" / "neuroguard_snn_v1.pt")
        
    set_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[NeuroGuard SNN Training] Using device: {device}", flush=True)
    
    # 1. Datasets
    print("[1/4] Generating deterministic synthetic temporal motion dataset...", flush=True)
    train_dataset = SyntheticMotionDataset(num_samples_per_class=300, seed=42)
    val_dataset = SyntheticMotionDataset(num_samples_per_class=100, seed=1337)
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    
    print(f"      Train samples: {len(train_dataset)} | Val samples: {len(val_dataset)}", flush=True)
    
    # 2. Model & Loss & Optimizer
    print("[2/4] Initializing NeuroGuardSNN model...", flush=True)
    model = NeuroGuardSNN().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)
    
    # 3. Training Loop
    print(f"[3/4] Training for {epochs} epochs...", flush=True)
    best_val_acc = 0.0
    best_train_acc = 0.0
    
    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        train_correct = 0
        total_train = 0
        
        for data, targets in train_loader:
            data, targets = data.to(device), targets.to(device)
            optimizer.zero_grad()
            
            spk_rec, mem_rec, spike_counts = model(data)
            
            loss = criterion(spike_counts, targets)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item() * targets.size(0)
            preds = spike_counts.argmax(dim=1)
            train_correct += (preds == targets).sum().item()
            total_train += targets.size(0)
            
        epoch_train_loss = train_loss / total_train
        epoch_train_acc = (train_correct / total_train) * 100.0
        best_train_acc = max(best_train_acc, epoch_train_acc)
        
        # Validation
        model.eval()
        val_loss = 0.0
        val_correct = 0
        total_val = 0
        
        with torch.no_grad():
            for data, targets in val_loader:
                data, targets = data.to(device), targets.to(device)
                spk_rec, mem_rec, spike_counts = model(data)
                
                loss = criterion(spike_counts, targets)
                val_loss += loss.item() * targets.size(0)
                
                preds = spike_counts.argmax(dim=1)
                val_correct += (preds == targets).sum().item()
                total_val += targets.size(0)
                
        epoch_val_loss = val_loss / total_val
        epoch_val_acc = (val_correct / total_val) * 100.0
        
        if epoch_val_acc > best_val_acc:
            best_val_acc = epoch_val_acc
            
        print(f"Epoch {epoch:02d}/{epochs:02d} | Train Loss: {epoch_train_loss:.4f} | Train Acc: {epoch_train_acc:.2f}% | Val Loss: {epoch_val_loss:.4f} | Val Acc: {epoch_val_acc:.2f}%", flush=True)

    # 4. Save Checkpoint
    print("[4/4] Saving model checkpoint...", flush=True)
    save_dir = Path(save_path).parent
    save_dir.mkdir(parents=True, exist_ok=True)
    
    torch.save({
        "epoch": epochs,
        "model_state_dict": model.state_dict(),
        "train_acc": best_train_acc,
        "best_val_acc": best_val_acc,
        "classes": {0: "Human", 1: "Animal", 2: "Background"}
    }, save_path)
    
    file_size_kb = os.path.getsize(save_path) / 1024.0
    print(f"Saved checkpoint to {save_path} ({file_size_kb:.1f} KB)", flush=True)
    print(f"Final Best Validation Accuracy: {best_val_acc:.2f}%", flush=True)
    return best_val_acc

if __name__ == "__main__":
    train_snn()
