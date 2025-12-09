import torch
import clip
from PIL import Image
import os
import sys

# Add parent directory to path to import database if needed
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class CLIPTagger:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CLIPTagger, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        if self.initialized:
            return
            
        print("Initializing CLIP Tagger...")
        # Force CPU as requested to avoid CUDA compatibility issues
        self.device = "cpu"
        print(f"Using device: {self.device}")
        
        # Load model
        try:
            self.model, self.preprocess = clip.load("ViT-B/32", device=self.device)
            self.initialized = True
            self.text_features = None
            self.tags_list = []
            self.load_tags()
        except Exception as e:
            print(f"Error loading CLIP model: {e}")
            self.initialized = False

    def load_tags(self):
        """Load tags from file and pre-compute embeddings."""
        tags_file = os.path.join(os.path.dirname(__file__), 'tags.txt')
        cache_file = os.path.join(os.path.dirname(__file__), 'tags_embeddings.pt')
        
        if not os.path.exists(tags_file):
            print(f"Tags file not found at {tags_file}")
            return
            
        try:
            with open(tags_file, 'r') as f:
                # Read tags, strip whitespace, remove empty lines and duplicates
                raw_tags = [line.strip().lower() for line in f.readlines()]
                self.tags_list = sorted(list(set([t for t in raw_tags if t])))
                
            print(f"Loaded {len(self.tags_list)} unique tags.")
            
            # Check for cached embeddings
            if os.path.exists(cache_file):
                print("Loading cached text embeddings...")
                try:
                    cached_data = torch.load(cache_file, map_location=self.device)
                    # Verify cache matches current tags
                    if cached_data.get('tags') == self.tags_list:
                        self.text_features = cached_data['features']
                        print("Cached embeddings loaded successfully.")
                        return
                    else:
                        print("Cache mismatch (tags changed). Re-computing...")
                except Exception as e:
                    print(f"Error loading cache: {e}")
            
            # Pre-compute text features in batches
            print("Pre-computing text embeddings...")
            text_features_list = []
            batch_size = 100
            
            for i in range(0, len(self.tags_list), batch_size):
                batch_tags = self.tags_list[i:i + batch_size]
                print(f"Processing batch {i}/{len(self.tags_list)}...")
                text_inputs = torch.cat([clip.tokenize(f"a photo of a {t}") for t in batch_tags]).to(self.device)
                
                with torch.no_grad():
                    batch_features = self.model.encode_text(text_inputs)
                    batch_features /= batch_features.norm(dim=-1, keepdim=True)
                    text_features_list.append(batch_features)
            
            self.text_features = torch.cat(text_features_list)
            
            # Save cache
            try:
                print("Saving embeddings cache...")
                torch.save({
                    'tags': self.tags_list,
                    'features': self.text_features
                }, cache_file)
            except Exception as e:
                print(f"Error saving cache: {e}")
                
            print("Text embeddings computed and cached.")
            
        except Exception as e:
            print(f"Error loading tags: {e}")

    def generate_tags(self, image_path, top_k=10, threshold=0.20):
        """
        Generate tags for an image.
        Returns a list of dicts: {'name': tag, 'confidence': score}
        """
        if not self.initialized or self.text_features is None:
            print("Tagger not initialized or tags not loaded.")
            return []
            
        try:
            image = self.preprocess(Image.open(image_path)).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                image_features = self.model.encode_image(image)
                image_features /= image_features.norm(dim=-1, keepdim=True)
                
                # Calculate similarity (cosine similarity since vectors are normalized)
                # We multiply by 100 to make it easier to read, or just use raw values.
                # Let's use raw cosine similarity (0-1 range usually)
                similarity = (image_features @ self.text_features.T)
                values, indices = similarity[0].topk(top_k)
                
            results = []
            print(f"Top {top_k} raw scores for {os.path.basename(image_path)}:")
            for value, index in zip(values, indices):
                score = value.item()
                tag_name = self.tags_list[index]
                print(f"  - {tag_name}: {score:.4f}")
                
                if score >= threshold:
                    results.append({
                        'name': tag_name,
                        'confidence': round(score, 4),
                        'is_auto': True
                    })
            
            return results
            
        except Exception as e:
            print(f"Error generating tags for {image_path}: {e}")
            return []

# Global instance
tagger = CLIPTagger()

if __name__ == "__main__":
    # Test run
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        if os.path.exists(image_path):
            tags = tagger.generate_tags(image_path)
            print(f"Tags for {image_path}:")
            for t in tags:
                print(f"- {t['name']} ({t['confidence']:.2%})")
        else:
            print("Image not found.")
    else:
        print("Usage: python tagger.py <image_path>")
