"""RAG retrieval system using ChromaDB and sentence-transformers."""

from pathlib import Path
import yaml
import logging
from typing import List, Dict, Optional, Any


class CivKnowledgeRAG:
    """RAG system for Civilization VI knowledge using ChromaDB and sentence-transformers."""
    
    def __init__(
        self, 
        data_dir: Path, 
        persist_dir: str = ".chromadb",
        embedding_model: str = "all-MiniLM-L6-v2",
        collection_name: str = "civ6_knowledge"
    ):
        """Initialize RAG with ChromaDB and sentence-transformers.
        
        Args:
            data_dir: Path to directory containing YAML knowledge files
            persist_dir: Directory for ChromaDB persistence
            embedding_model: Sentence transformer model name
            collection_name: Name for the ChromaDB collection
        """
        self.data_dir = Path(data_dir)
        self.persist_dir = persist_dir
        self.embedding_model_name = embedding_model
        self.collection_name = collection_name
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        
        # Initialize embedding model (lazy imports for fast startup)
        try:
            from sentence_transformers import SentenceTransformer
            self.logger.info(f"Loading embedding model {embedding_model} …")
            self.embedding_model = SentenceTransformer(embedding_model)
        except Exception as e:
            self.logger.error(f"Failed to load embedding model {embedding_model}: {e}")
            raise
        
        # Initialize ChromaDB
        try:
            import chromadb
            self.chroma_client = chromadb.PersistentClient(path=persist_dir)
            self.collection = self.chroma_client.get_or_create_collection(
                name=collection_name,
                metadata={"description": "Civilization VI knowledge base"}
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
            
    def _chunk_yaml_data(self, data: Any, source_file: str, category: str) -> List[Dict[str, str]]:
        """Convert YAML data into chunks for indexing.
        
        Args:
            data: Parsed YAML data
            source_file: Name of source file
            category: Category type (leaders, tech_tree, etc.)
            
        Returns:
            List of chunks with content, source, and metadata
        """
        chunks = []
        
        if category == "leaders":
            if isinstance(data, dict) and "leaders" in data:
                for leader in data["leaders"]:
                    content = f"LEADER: {leader.get('name', 'Unknown')} ({leader.get('civilization', 'Unknown')}) — "
                    content += f"Leader Ability: {leader.get('leader_ability', {}).get('name', 'Unknown')} - {leader.get('leader_ability', {}).get('description', 'No description')}. "
                    content += f"Civ Ability: {leader.get('civ_ability', {}).get('name', 'Unknown')} - {leader.get('civ_ability', {}).get('description', 'No description')}. "
                    content += f"Unique Unit: {leader.get('unique_unit', {}).get('name', 'Unknown')} (replaces {leader.get('unique_unit', {}).get('replaces', 'Unknown')}) - {leader.get('unique_unit', {}).get('description', 'No description')}. "
                    content += f"Unique Infrastructure: {leader.get('unique_infrastructure', {}).get('name', 'Unknown')} - {leader.get('unique_infrastructure', {}).get('description', 'No description')}. "
                    content += f"Play Style: {leader.get('play_style', 'No strategy notes')}"
                    
                    chunks.append({
                        "content": content,
                        "source": source_file,
                        "metadata": {
                            "category": category,
                            "leader_name": leader.get('name', 'Unknown'),
                            "civilization": leader.get('civilization', 'Unknown')
                        }
                    })
        
        elif category == "tech_tree":
            if isinstance(data, dict) and "tech_tree" in data:
                for era, techs in data["tech_tree"].items():
                    if isinstance(techs, list):
                        for tech in techs:
                            content = f"TECHNOLOGY: {tech.get('name', 'Unknown')} ({tech.get('era', 'Unknown')} Era) — "
                            prereqs = tech.get('prerequisites', [])
                            content += f"Prerequisites: {', '.join(prereqs) if prereqs else 'None'}. "
                            content += f"Eureka: {tech.get('eureka', 'Unknown')}. "
                            unlocks = tech.get('unlocks', [])
                            content += f"Unlocks: {', '.join(unlocks) if unlocks else 'Nothing listed'}"
                            
                            chunks.append({
                                "content": content,
                                "source": source_file,
                                "metadata": {
                                    "category": category,
                                    "tech_name": tech.get('name', 'Unknown'),
                                    "era": era
                                }
                            })
        
        elif category == "civic_tree":
            if isinstance(data, dict) and "civic_tree" in data:
                for era, civics in data["civic_tree"].items():
                    if isinstance(civics, list):
                        for civic in civics:
                            content = f"CIVIC: {civic.get('name', 'Unknown')} ({civic.get('era', 'Unknown')} Era) — "
                            prereqs = civic.get('prerequisites', [])
                            content += f"Prerequisites: {', '.join(prereqs) if prereqs else 'None'}. "
                            content += f"Inspiration: {civic.get('inspiration', 'Unknown')}. "
                            unlocks = civic.get('unlocks', [])
                            content += f"Unlocks: {', '.join(unlocks) if unlocks else 'Nothing listed'}"
                            
                            chunks.append({
                                "content": content,
                                "source": source_file,
                                "metadata": {
                                    "category": category,
                                    "civic_name": civic.get('name', 'Unknown'),
                                    "era": era
                                }
                            })
        
        elif category == "districts":
            if isinstance(data, dict) and "districts" in data:
                for district in data["districts"]:
                    content = f"DISTRICT: {district.get('name', 'Unknown')} — "
                    content += f"Base Cost: {district.get('base_cost', 'Unknown')}. "
                    content += f"Specialist Yield: {district.get('specialist_yield', 'None')}. "
                    
                    # Adjacency bonuses
                    adj_bonuses = district.get('adjacency_bonuses', {})
                    if adj_bonuses:
                        content += "Adjacency Bonuses: "
                        for bonus_type, bonuses in adj_bonuses.items():
                            if isinstance(bonuses, list):
                                content += f"{bonus_type.title()}: {', '.join(bonuses)}. "
                    
                    # Buildings
                    buildings = district.get('buildings', [])
                    if buildings:
                        content += "Buildings: "
                        for building in buildings:
                            if isinstance(building, dict):
                                content += f"{building.get('name', 'Unknown')} ({building.get('effects', 'No effects')}); "
                    
                    content += f"Placement Tips: {district.get('placement_tips', 'No specific tips')}"
                    
                    chunks.append({
                        "content": content,
                        "source": source_file,
                        "metadata": {
                            "category": category,
                            "district_name": district.get('name', 'Unknown')
                        }
                    })
        
        elif category == "wonders":
            if isinstance(data, dict) and "wonders" in data:
                for wonder in data["wonders"]:
                    content = f"WONDER: {wonder.get('name', 'Unknown')} ({wonder.get('era', 'Unknown')} Era) — "
                    content += f"Requirement: {wonder.get('tech_or_civic_requirement', 'Unknown')}. "
                    content += f"Effects: {wonder.get('effects', 'No effects listed')}. "
                    content += f"Placement: {wonder.get('placement_requirements', 'No specific requirements')}. "
                    content += f"Strategic Value: {wonder.get('strategic_value', 'No assessment')}"
                    
                    chunks.append({
                        "content": content,
                        "source": source_file,
                        "metadata": {
                            "category": category,
                            "wonder_name": wonder.get('name', 'Unknown'),
                            "era": wonder.get('era', 'Unknown')
                        }
                    })
        
        elif category == "units":
            if isinstance(data, dict) and "units" in data:
                for unit in data["units"]:
                    content = f"UNIT: {unit.get('name', 'Unknown')} ({unit.get('era', 'Unknown')} Era, {unit.get('type', 'Unknown')}) — "
                    content += f"Combat Strength: {unit.get('combat_strength', 'N/A')}, "
                    if unit.get('ranged_strength'):
                        content += f"Ranged Strength: {unit.get('ranged_strength')}, "
                    content += f"Movement: {unit.get('movement', 'Unknown')}, "
                    if unit.get('range'):
                        content += f"Range: {unit.get('range')}, "
                    content += f"Special Abilities: {unit.get('special_abilities', 'None')}. "
                    content += f"Upgrade Path: {unit.get('upgrade_path', 'None')}"
                    
                    chunks.append({
                        "content": content,
                        "source": source_file,
                        "metadata": {
                            "category": category,
                            "unit_name": unit.get('name', 'Unknown'),
                            "era": unit.get('era', 'Unknown'),
                            "unit_type": unit.get('type', 'Unknown')
                        }
                    })
        
        elif category == "governments":
            if isinstance(data, dict) and "governments" in data:
                for gov in data["governments"]:
                    content = f"GOVERNMENT: {gov.get('name', 'Unknown')} ({gov.get('era', 'Unknown')} Era) — "
                    policy_slots = gov.get('policy_slots', {})
                    content += f"Policy Slots: {policy_slots.get('military', 0)} Military, {policy_slots.get('economic', 0)} Economic, {policy_slots.get('diplomatic', 0)} Diplomatic, {policy_slots.get('wildcard', 0)} Wildcard. "
                    content += f"Inherent Bonus: {gov.get('inherent_bonus', 'None')}. "
                    content += f"Legacy Bonus: {gov.get('legacy_bonus', 'None')}"
                    
                    chunks.append({
                        "content": content,
                        "source": source_file,
                        "metadata": {
                            "category": category,
                            "government_name": gov.get('name', 'Unknown'),
                            "era": gov.get('era', 'Unknown')
                        }
                    })
        
        else:
            # Generic handler for other categories
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, list):
                        for i, item in enumerate(value):
                            if isinstance(item, dict):
                                content = f"{category.upper()}: {item.get('name', f'{key}_{i}')} — "
                                # Add all key-value pairs as content
                                for k, v in item.items():
                                    if k != 'name':
                                        content += f"{k.replace('_', ' ').title()}: {v}. "
                                
                                chunks.append({
                                    "content": content.strip(),
                                    "source": source_file,
                                    "metadata": {
                                        "category": category,
                                        "item_name": item.get('name', f'{key}_{i}'),
                                        "subcategory": key
                                    }
                                })
                    elif isinstance(value, dict):
                        for subkey, subvalue in value.items():
                            content = f"{category.upper()}: {subkey} — {subvalue}"
                            chunks.append({
                                "content": content,
                                "source": source_file,
                                "metadata": {
                                    "category": category,
                                    "item_name": subkey,
                                    "subcategory": key
                                }
                            })
        
        return chunks
    
    def build_index(self) -> int:
        """Load all YAML files, chunk them, embed, and index. Returns chunk count."""
        if not self.data_dir.exists():
            self.logger.error(f"Data directory {self.data_dir} does not exist")
            return 0
        
        all_chunks = []
        yaml_files = list(self.data_dir.glob("*.yaml")) + list(self.data_dir.glob("*.yml"))
        
        if not yaml_files:
            self.logger.warning(f"No YAML files found in {self.data_dir}")
            return 0
        
        for yaml_file in yaml_files:
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                
                # Extract category from filename
                category = yaml_file.stem
                
                # Chunk the data
                chunks = self._chunk_yaml_data(data, yaml_file.name, category)
                all_chunks.extend(chunks)
                
                self.logger.info(f"Processed {len(chunks)} chunks from {yaml_file.name}")
                
            except Exception as e:
                self.logger.warning(f"Failed to process {yaml_file}: {e}")
                continue
        
        if not all_chunks:
            self.logger.warning("No chunks created from YAML files")
            return 0
        
        # Create embeddings and add to ChromaDB
        try:
            # Extract content for embedding
            contents = [chunk["content"] for chunk in all_chunks]
            
            # Generate embeddings
            self.logger.info(f"Generating embeddings for {len(contents)} chunks...")
            embeddings = self.embedding_model.encode(contents, convert_to_tensor=False, show_progress_bar=True)
            
            # Prepare data for ChromaDB
            ids = [f"chunk_{i}" for i in range(len(all_chunks))]
            metadatas = []
            for chunk in all_chunks:
                metadata = chunk["metadata"].copy()
                metadata["source"] = chunk["source"]
                metadatas.append(metadata)
            
            # Clear existing collection and add new data
            try:
                # Try to delete existing data - this may fail if collection is empty
                existing_count = self.collection.count()
                if existing_count > 0:
                    # Get all IDs and delete them
                    existing_data = self.collection.get()
                    if existing_data["ids"]:
                        self.collection.delete(ids=existing_data["ids"])
            except Exception as e:
                self.logger.warning(f"Could not clear existing collection: {e}")
                # Recreate collection if delete fails
                self.chroma_client.delete_collection(name=self.collection_name)
                self.collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Civilization VI knowledge base"}
                )
            
            # Add to collection
            self.collection.add(
                embeddings=embeddings.tolist(),
                documents=contents,
                metadatas=metadatas,
                ids=ids
            )
            
            self.logger.info(f"Successfully indexed {len(all_chunks)} chunks")
            return len(all_chunks)
            
        except Exception as e:
            self.logger.error(f"Failed to build index: {e}")
            return 0
    
    def query(self, question: str, top_k: int = 8) -> List[Dict[str, Any]]:
        """Retrieve relevant knowledge chunks. Returns list of {content, source, score}."""
        try:
            # Check if collection has any documents
            collection_count = self.collection.count()
            if collection_count == 0:
                self.logger.warning("Collection is empty, cannot query")
                return []
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([question], convert_to_tensor=False)
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=min(top_k, collection_count)
            )
            
            # Format results
            formatted_results = []
            if results["documents"] and len(results["documents"]) > 0:
                documents = results["documents"][0]  # First query result
                metadatas = results["metadatas"][0] if results["metadatas"] else [{}] * len(documents)
                distances = results["distances"][0] if results["distances"] else [0.0] * len(documents)
                
                for doc, metadata, distance in zip(documents, metadatas, distances):
                    formatted_results.append({
                        "content": doc,
                        "source": metadata.get("source", "Unknown"),
                        "score": 1.0 - distance,  # Convert distance to similarity score
                        "metadata": metadata
                    })
            
            return formatted_results
            
        except Exception as e:
            self.logger.error(f"Failed to query: {e}")
            return []
    
    def format_context(self, results: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks as context string for LLM prompt injection."""
        if not results:
            return "No relevant knowledge found."
        
        context_parts = []
        for i, result in enumerate(results, 1):
            source = result.get("source", "Unknown")
            content = result.get("content", "")
            score = result.get("score", 0.0)
            
            context_parts.append(f"[{i}] ({source}, relevance: {score:.2f})\n{content}")
        
        return "\n\n".join(context_parts)
