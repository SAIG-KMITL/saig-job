<script lang="ts">
  import Card from '$lib/components/Card.svelte';
  import { TOUR_STEPS } from './docs';
  import Icon from '$lib/components/Icon.svelte';
</script>

<ol class="steps">
  {#each TOUR_STEPS as step, index (step.title)}
    <li>
      <Card>
        <div class="step">
          <span class="num">{index + 1}</span>
          <Icon icon={step.icon} size={18} class="icon" />
          <div>
            <h3 class="title">{step.title}</h3>
            <p class="text">{step.text}</p>
          </div>
        </div>
      </Card>
    </li>
  {/each}
</ol>

<style>
  .steps {
    display: grid;
    gap: var(--sp-3);
    margin: 0;
    padding: 0;
    list-style: none;
    max-width: 760px;
  }
  .step {
    display: grid;
    grid-template-columns: auto auto 1fr;
    gap: var(--sp-3);
    align-items: start;
  }
  .num {
    display: grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
    font-size: var(--fs-sm);
    font-weight: 600;
  }
  .step :global(.icon) {
    color: var(--accent);
    margin-top: 2px;
  }
  .title {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-md);
  }
  .text {
    margin: 0;
    color: var(--text-muted);
  }
</style>
