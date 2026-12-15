# AI Usage in Our Capstone Project

Integrating AI tools into our workflow had distinct advantages but also introduced substantial friction in certain areas. It served as a useful accelerator for some tasks, while actively hindering progress in others due to outdated knowledge.

## Code Generation
The AI was effective at generating code. Whether creating boilerplate structures or implementing standard algorithms, it helped reduce initial implementation time. It allowed us to move past the "blank page" phase quickly, providing a starting point for us to refine and integrate.

## Dependency Management Challenges
While code generation was a strength, the AI was often the wrong tool for solving complex dependency issues. We faced significant challenges when attempting to resolve conflicts with `uv` and JAX. 

Solving these dependency conflicts took many iterations and wasted hours of development time. The core issue appears to be the rapid development pace of libraries like JAX; the Large Language Models (LLMs) often rely on outdated training data. Consequently, the models frequently suggested version combinations or configurations that were no longer valid or compatible with the latest releases, leading to a long, frustrating process of trial and error before a working setup was found.

## Conclusion
While the AI's ability to generate code and assist with logic was helpful, it is clearly not a reliable solution for bleeding-edge configuration management. Its limitations became apparent when dealing with rapidly evolving ecosystems, requiring manual intervention to fix what the AI could not.
It is useful for writeups (like this one)
 
