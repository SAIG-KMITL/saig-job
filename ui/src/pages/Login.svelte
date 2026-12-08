<script lang="ts">
  import type { PageProps } from '$lib/types';

  import Eye from '~icons/material-symbols/visibility-outline';
  import EyeOff from '~icons/material-symbols/visibility-off-outline';
  import { login, loginErrorText, safeNext } from '$lib/auth';
  import { navigate, route } from '$lib/stores/route.svelte';
  import Button from '$lib/components/Button.svelte';
  import Field from '$lib/components/Field.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Input from '$lib/components/Input.svelte';
  import Card from '$lib/components/Card.svelte';
  import Logo from '$lib/shell/Logo.svelte';

  let props: PageProps = $props();

  let username = $state('');
  let password = $state('');
  let showPassword = $state(false);
  let busy = $state(false);
  let error = $state('');

  const next = $derived(safeNext(route.current?.kind === 'match' ? route.current.query.get('next') : null));

  async function submit(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    busy = true;
    error = '';
    try {
      await login(username.trim(), password);
      navigate(next, true);
    } catch (err) {
      error = loginErrorText(err);
      password = '';
    } finally {
      busy = false;
    }
  }
</script>

<div class="page">
  <div class="box">
    <Card elevated>
      <div class="inner">
        <div class="brand"><Logo /></div>
        <p class="sub">Sign in with your Linux account</p>
        <form class="form" onsubmit={submit}>
          <Field label="Username" id="username">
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
                  icon={showPassword ? EyeOff : Eye}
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
    </Card>
    <p class="foot">{window.location.host}</p>
  </div>
</div>

<style>
  .page {
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: var(--sp-4);
    background: var(--bg);
  }
  .box {
    width: 380px;
    max-width: 100%;
    display: grid;
    gap: var(--sp-4);
  }
  .inner {
    padding: var(--sp-6) var(--sp-5);
    display: grid;
    gap: var(--sp-2);
  }
  .brand {
    display: flex;
    justify-content: center;
    font-size: var(--fs-lg);
  }
  .sub {
    margin: 0 0 var(--sp-4);
    text-align: center;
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
    top: 1px;
    right: 1px;
  }
  .error {
    margin: 0;
    color: var(--danger);
    font-size: var(--fs-sm);
  }
  .foot {
    margin: 0;
    text-align: center;
    font-size: var(--fs-xs);
    color: var(--text-faint);
  }
</style>
