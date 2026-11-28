# LinkedIn Idea to Post – Domain

This directory contains the core domain models and boundary contracts, ensuring the domain module remains independent of
external implementation details.

## Main Components

### 1. [post.py](post.py)

Defines the `Post` class, representing a LinkedIn post.

| Attribute      | Description                                                                              |
|----------------|------------------------------------------------------------------------------------------|
| **body**       | The post's formatted textual content (preserving LinkedIn-native Unicode styling, emojis, and links). |
| **word_count** | Number of whitespace-delimited words in `body` (computed automatically if omitted).      |
| **hashtags**   | The hashtags contained in the post.                                                      |
| **Metadata**   | Additional information associated with the post, such as timestamps, origin, and status. |

Defines the `PostEmbedding` class, presenting the embedding of a `Post`.

| Attribute           | Description                                                          |
|---------------------|----------------------------------------------------------------------|
| **post_id**         | The `id` of the post referenced.                                     |
| **embedding_model** | The name of the embedding model used for creating the embedding.     |
| **vector**          | The embedding vector, i.e. an array of float.                        |
| **Metadata**        | Additional information associated with the post, such as timestamps. |

**Timestamps:** All timestamps use UTC to ensure consistency across different time zones.

### 2. [drafting.py](drafting.py)

Defines the `DraftWriter` protocol, which abstracts the logic responsible for transforming the user's idea into a
LinkedIn post draft.

| Method                                  | Description                                           |
|-----------------------------------------|-------------------------------------------------------|
| `write(request: DraftRequest) -> Draft` | Generates a LinkedIn post draft from the user's idea. |

### 3. [query.py](query.py) & [insights.py](insights.py)

Defines standardized query filters, sorting primitives, and extensible topic clustering models:

- **`MatchMode` (`or` | `and`)** and **`MultiValueFilter[T]`**: Generic multi-value filter reusable across hashtags and future multi-value attributes.
- **`SortDirection` (`asc` | `desc`)**, **`PostSortField`**, **`ClusterSortField`**: Standardized sorting across storage and analytics queries.
- **`ClusterMode` (`hashtag` | `semantic` | `full_text` | `hybrid`)**, **`TopicCluster`**, **`ClusterQuery`**: Extensible offline analytics models for grouping posts into navigable topic clusters.

### 4. [storage.py](storage.py)

Defines the `PostStorage` protocol for CRUD and analytics operations on `Post` objects.

| Method                              | Input                                                                                       | Output               | Description                                                                        |
|-------------------------------------|---------------------------------------------------------------------------------------------|----------------------|------------------------------------------------------------------------------------|
| `save(post)`                        | `Post`                                                                                      | `None`               | Saves a post to the SQLite database.                                               |
| `delete(post_id)`                   | `UUID`                                                                                      | `None`               | Deletes the post by ID.                                                            |
| `get(post_id)`                      | `UUID`                                                                                      | `Post \| None`       | Retrieves a post by ID, or returns `None` if it is not found.                      |
| `get_all(PostGetQuery)`             | `PostGetQuery`, specifying status, origin, hashtag filters, sorting, and pagination         | `list[Post]`         | Retrieves posts with optional filtering, sorting (`asc`/`desc`), and pagination.   |
| `get_hashtag_clusters(ClusterQuery)`| `ClusterQuery`, specifying hashtag filter, sort field/direction, and pagination             | `list[TopicCluster]` | Groups posts by hashtag into paginated `TopicCluster` counts.                      |

Defines the `PostEmbeddingStorage` protocol for CRUD operations on `PostEmbedding` objects.

| Method                  | Input                                                                            | Output                  | Description                                                                              |
|-------------------------|----------------------------------------------------------------------------------|-------------------------|------------------------------------------------------------------------------------------|
| `save(post_embedding)`  | `PostEmbedding`                                                                  | `None`                  | Saves a post emdding to the SQLite database.                                             |
| `delete(post_id)`       | `UUID`                                                                           | `None`                  | Deletes the post embedding by post ID.                                                   |
| `get(post_id)`          | `UUID`                                                                           | `PostEmbedding \| None` | Retrieves a post embedding by ID, or returns `None` if it is not found.                  |
| `get_all(PostGetQuery)` | `PostGetQuery`, specifying status and origin filters, page size, and page number | `list[PostEmbedding]`   | Retrieves post embeddings from newest to oldest, with optional filtering and pagination. |

### 4. [retrieval.py](retrieval.py)

Defines the `PostRetriever` protocol for advanced searches on `Post` objects, such as Full-Text searches and
semantic/vector searches.

| Method                              | Input                                                                                      | Output       | Description                                              |
|-------------------------------------|--------------------------------------------------------------------------------------------|--------------|----------------------------------------------------------|
| `full_text_search(PostSearchQuery)` | `PostSearchQuery`, specifying search text, the status and origin filters, and max results. | `list[Post]` | Retrieves posts based on FTS5 and BM25 algorithms.       |
| `semantic_search(PostSearchQuery)`  | `PostSearchQuery`, specifying search text, the status and origin filters, and max results. | `list[Post]` | Retrieves posts based on semantic (i.e. `PostEmbedding`. |

### 5. [embedding.py](embedding.py)

Defines the `EmbeddingGenerator` protocol for building embedding vectors from `Post` objects, to be used for semantic
search.

| Method           | Input  | Output        | Description                                           |
|------------------|--------|---------------|-------------------------------------------------------|
| `generate(Post)` | `Post` | `list[float]` | A dense vector embeddings for a single `Post` object. |
