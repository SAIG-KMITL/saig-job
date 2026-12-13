<script lang="ts">
  import type { PageProps } from '$lib/api/types';

  import Eye from '~icons/material-symbols/visibility-outline';
  import EyeOff from '~icons/material-symbols/visibility-off-outline';
  import { credentialsError, login, loginErrorText, safeNext } from '$lib/api/auth';
  import { navigate, route } from '$lib/stores/route.svelte';
  import { singleFlight } from '$lib/api/singleFlight';
  import Button from '$lib/components/Button.svelte';
  import Field from '$lib/components/Field.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Input from '$lib/components/Input.svelte';

  let props: PageProps = $props();

  let username = $state('');
  let password = $state('');
  let showPassword = $state(false);
  let busy = $state(false);
  let error = $state('');

  const next = $derived(safeNext(route.current?.kind === 'match' ? route.current.query.get('next') : null));

  async function attempt(name: string, secret: string): Promise<void> {
    busy = true;
    error = '';
    try {
      await login(name, secret);
      navigate(next, true);
    } catch (err) {
      error = loginErrorText(err);
      password = '';
    } finally {
      busy = false;
    }
  }

  const sendLogin = singleFlight(attempt);

  async function submit(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (busy) return;
    const problem = credentialsError(username, password);
    if (problem) {
      error = problem;
      return;
    }
    await sendLogin(username.trim(), password);
  }
</script>

<div class="page">
  <div class="panel">
    <img class="logo" src="/brand/logo@2x.png" alt="SAIG" width="220" height="112" />
    <h1 class="title">Sign in</h1>
    <p class="sub">Use your Linux user name and password.</p>
    <form class="form" onsubmit={submit}>
      <Field label="User name" id="username">
        <Input id="username" bind:value={username} autocomplete="username" autofocus invalid={!!error} />
      </Field>
      <Field label="Password" id="password">
        <div class="pw">
          <Input
            id="password"
            type={showPassword ? 'text' : 'password'}
            bind:value={password}
            autocomplete="current-password"
            invalid={!!error}
          />
          <span class="toggle">
            <IconButton
              label={showPassword ? 'Hide password' : 'Show password'}
              icon={showPassword ? Eye : EyeOff}
              size={16}
              onclick={() => (showPassword = !showPassword)}
            />
          </span>
        </div>
      </Field>
      {#if error}<p class="error" role="alert">{error}</p>{/if}
      <Button variant="primary" type="submit" full loading={busy}>Sign in</Button>
    </form>
  </div>
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: flex-start;
    padding: 12vh var(--sp-4) var(--sp-4);
    background: var(--panel);
  }
  .panel {
    width: 360px;
    max-width: 100%;
    display: grid;
    gap: var(--sp-4);
  }
  .logo {
    justify-self: center;
    width: auto;
    height: 112px;
    margin-bottom: var(--sp-5);
  }
  .title {
    text-align: center;
    margin: 0;
    font-size: 28px;
    font-weight: 700;
    color: var(--brand-title);
  }
  .sub {
    text-align: center;
    margin: calc(-1 * var(--sp-2)) 0 var(--sp-2);
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .form {
    display: grid;
    gap: var(--sp-4);
  }
  .pw {
    position: relative;
  }
  .toggle {
    position: absolute;
    top: 50%;
    right: var(--sp-2);
    transform: translateY(-50%);
  }
  .error {
    margin: 0;
    color: var(--bad-text);
    font-size: var(--fs-sm);
  }
</style>
