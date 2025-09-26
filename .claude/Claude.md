# Claude.md - Code Generation Guidelines

<best_practices>

## Universal Engineering Principles

### Naming Conventions
- Use intention-revealing names that clearly communicate purpose and usage
- Prefer descriptive names over comments (e.g., `calculateDiscountedPrice` over `calc`)
- Use consistent vocabulary: one concept per word throughout the codebase
- Class names: Nouns in PascalCase (`UserAccount`, `PaymentProcessor`) 
- Method/Function names: Verbs in camelCase for javascript (`getUserById`, `processPayment`), snake case for python (`get_user_by_id`), start with _ if a private methot (`self._get_user_by_id`)
- Constants: SCREAMING_SNAKE_CASE (`MAX_RETRY_ATTEMPTS`, `API_TIMEOUT_SECONDS`)

### Function Design
- Maximum 20 lines per function, ideally 5-15 lines
- Single Responsibility: Each function performs exactly one operation
- Maximum 3 parameters; prefer objects for multiple related parameters
- Pure functions when possible: no side effects, deterministic outputs
- Clear error handling using exceptions over error codes
- Return early to reduce nesting depth

### Code Quality Standards
- DRY (Don't Repeat Yourself): Extract common logic into reusable functions
- YAGNI (You Aren't Gonna Need It): Implement only what's currently required
- Prefer composition over inheritance
- Dependency injection over hard-coded dependencies
- Explicit is better than implicit

<frontend>

### React/TypeScript Standards

#### Component Architecture
- Functional components with hooks exclusively (no class components)
- Single Responsibility: One component, one concern
- Container/Presentation pattern for separation of logic and display
- Custom hooks for reusable business logic
- Component files: 150 lines maximum before requiring decomposition

#### TypeScript Practices
- Strict mode enabled (`"strict": true` in tsconfig.json)
- No `any` type usage; use `unknown` with type guards or generics
- Interface definitions for all component props
- Discriminated unions for complex state management
- Utility types (Partial, Omit, Pick) for type transformations
- Explicit return types for all functions

#### State Management
- Local state for component-specific data
- Context API for cross-component state (small to medium apps)
- Reducers with discriminated unions for complex state logic
- Immutable state updates only
- Memoization (useMemo, useCallback) for expensive operations

#### Performance Optimization
- React.memo for pure components with stable props
- Lazy loading with React.lazy and Suspense for code splitting
- Virtual scrolling for lists exceeding 100 items
- Debounce/throttle event handlers
- Minimize bundle size through tree shaking and dynamic imports

#### Styling Approach
- CSS Modules or styled-components for component-scoped styles
- Design system with consistent spacing, colors, and typography
- Mobile-first responsive design
- Accessibility: WCAG 2.1 AA compliance minimum
- Semantic HTML elements

</frontend>

<backend>

### Python Standards

#### Code Structure
- Type hints for all function signatures
- Docstrings for public APIs (Google style)
- Classes only when encapsulation or polymorphism is needed
- Prefer functions and modules for simple logic
- Maximum file length: 500 lines

#### Error Handling
- Custom exception classes for domain-specific errors
- Context managers for resource management
- Never silently catch exceptions
- Log errors with appropriate severity levels
- Fail fast at system boundaries

#### Data Processing
- Generators for memory-efficient iteration
- List comprehensions for simple transformations only
- Dataclasses or Pydantic models for structured data
- Async/await for I/O-bound operations
- Connection pooling for database access

#### API Design
- RESTful conventions for HTTP APIs
- Consistent error response format
- Request validation with Pydantic or similar
- Rate limiting and authentication middleware
- Comprehensive OpenAPI documentation

#### Configuration Management
- Environment variables for configuration
- Separate configs for development/staging/production
- No hardcoded credentials or secrets
- Validation of configuration on startup
- Feature flags for gradual rollouts

</backend>

<testing>

### Testing Philosophy
- Test behavior, not implementation
- **Never test private methods** - test only public APIs
- Focus on testing through public interfaces to ensure tests remain maintainable
- Private methods are implementation details that should be free to change
- Arrange-Act-Assert (AAA) pattern for test structure
- One assertion per test when feasible
- Descriptive test names that document behavior
- Fast, isolated, repeatable tests

### Test Coverage Strategy
- Unit Tests (70%): Isolated function/component testing
- Integration Tests (20%): Component interaction and API testing
- E2E Tests (10%): Critical user path validation
- Minimum 80% code coverage, focusing on business logic
- Mutation testing for critical algorithms

### Frontend Testing
- React Testing Library for component tests
- Mock external dependencies (API calls, timers)
- Test user interactions, not implementation details
- Snapshot tests sparingly, only for stable UI
- Visual regression testing for design systems

### Backend Testing
- Pytest with fixtures for test data
- Test only public functions and class methods (not private ones starting with _)
- Integration tests should test complete workflows through public APIs
- Mocking at system boundaries only
- Database tests with transactions and rollback
- API tests with mocked requests
- Performance benchmarks for critical paths

### Test Data Management
- Factories for test object creation
- Deterministic test data generation
- Separate test databases/environments
- Cleanup after each test run
- No dependencies between tests

</testing>

</best_practices>

<code_organization>
<!-- Repository-specific structure and conventions to be defined -->
</code_organization>

<code_writing_procedure>

## Development Workflow

### 1. Initial Implementation
- Understand requirements fully before coding
- Create minimal working implementation first
- Focus on correctness over optimization

### 2. Test Creation
- Write tests immediately after initial implementation
- Cover happy path, edge cases, and error conditions
- Ensure tests fail appropriately before fixes

### 3. Refactoring Phase
- Apply all applicable best practices from this document
- Extract common patterns into reusable components
- Optimize for readability and maintainability
- Ensure all tests remain green

### 4. Continuous Validation
- **Run existing tests after modifying any tested code area**
- Execute linting and type checking before commits
- Validate changes against acceptance criteria
- Update documentation for public API changes

### 5. Code Review Preparation
- Self-review using version control diff
- Verify no debug code or console statements remain
- Ensure consistent code formatting 

## Error Recovery Protocol
- When tests fail, analyze root cause before fixing
- Revert changes if refactoring breaks functionality
- Document unexpected behaviors or limitations
- Escalate architectural concerns early

## Performance Considerations
- Profile before optimizing
- Optimize critical paths only
- Document performance-critical code sections 

## Suggest updates to this file 
- Do this if only if there are MAJOR updates to the codebase, or major sources of confusion that 
- in most cases, you dont want to suggest updates to this file. 

</code_writing_procedure>