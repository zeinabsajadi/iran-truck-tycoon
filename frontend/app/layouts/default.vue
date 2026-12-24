<template>
  <div class="mx-auto flex min-h-full max-w-md flex-col bg-concrete">
    <AppHeader />
    <ConnectionBanner />
    <main class="flex-1 space-y-4 p-4">
      <slot />
    </main>
    <BottomNav />
  </div>
</template>
