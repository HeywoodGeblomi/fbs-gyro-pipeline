/* Exhaustive check, permutation level, no shortcuts.
 * For n items, every label multiset (composition of n into ordered positive parts:
 * items 0..c0-1 get label 0, next c1 get label 1, ...), and EVERY start arrangement
 * (all n! orders), compute by multi-source BFS over the full adjacent-swap graph on S_n:
 *   dA(p) = min #adjacent swaps from p to any arrangement whose label sequence is non-decreasing
 *   dB(p) = min #adjacent swaps from p to any arrangement with every label-0 item ahead of every other
 * and compare with
 *   predA(p) = #{positions i<j : lab[p_i] > lab[p_j]}
 *   predB(p) = #{positions i<j : lab[p_i] > 0 && lab[p_j] == 0}
 * Relabelling items does not change anything, so compositions cover all labellings up to
 * an item renaming, and all n! starts cover every reference order.  */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static int n; static int64_t N; static int32_t *nb;
static int64_t fact[13];
static void unrank(int64_t r, int *p){ int used[13]={0}; for(int i=0;i<n;i++){ int64_t f=fact[n-1-i]; int k=r/f; r%=f; for(int j=0;j<n;j++) if(!used[j]){ if(k==0){p[i]=j;used[j]=1;break;} k--; } } }
static int64_t rnk(const int *p){ int64_t r=0; for(int i=0;i<n;i++){ int c=0; for(int j=i+1;j<n;j++) if(p[j]<p[i]) c++; r+=c*fact[n-1-i]; } return r; }
int main(int argc,char**argv){
  n=atoi(argv[1]); fact[0]=1; for(int i=1;i<13;i++) fact[i]=fact[i-1]*i; N=fact[n];
  nb=malloc(sizeof(int32_t)*N*(n-1));
  #pragma omp parallel for schedule(static)
  for(int64_t r=0;r<N;r++){ int p[13]; unrank(r,p); for(int k=0;k<n-1;k++){ int t=p[k];p[k]=p[k+1];p[k+1]=t; nb[r*(n-1)+k]=(int32_t)rnk(p); t=p[k];p[k]=p[k+1];p[k+1]=t; } }
  int ncomp=1<<(n-1); long long okA=0,okB=0,tot=0,maxd=0; long long badA=0,badB=0;
  #pragma omp parallel for schedule(dynamic) reduction(+:okA,okB,tot,badA,badB) reduction(max:maxd)
  for(int mask=0;mask<ncomp;mask++){
    int lab[13]; int L=0; lab[0]=0; for(int i=1;i<n;i++){ if(mask>>(i-1)&1) L++; lab[i]=L; }
    uint8_t *dA=malloc(N), *dB=malloc(N); int32_t *q=malloc(sizeof(int32_t)*N);
    for(int pass=0;pass<2;pass++){
      uint8_t *d= pass?dB:dA; memset(d,255,N); int64_t h=0,t=0;
      for(int64_t r=0;r<N;r++){ int p[13]; unrank(r,p); int tgt=1;
        for(int k=0;k<n-1;k++){ int a=lab[p[k]],b=lab[p[k+1]]; if(pass==0? a>b : (a>0&&b==0)){tgt=0;break;} }
        if(tgt){ d[r]=0; q[t++]=r; } }
      while(h<t){ int32_t u=q[h++]; for(int k=0;k<n-1;k++){ int32_t v=nb[(int64_t)u*(n-1)+k]; if(d[v]==255){ d[v]=d[u]+1; q[t++]=v; } } }
    }
    for(int64_t r=0;r<N;r++){ int p[13]; unrank(r,p); long pa=0,pb=0;
      for(int i=0;i<n;i++) for(int j=i+1;j<n;j++){ int a=lab[p[i]],b=lab[p[j]]; pa+= a>b; pb+= (a>0&&b==0); }
      tot++; if(dA[r]==pa) okA++; else { if(badA<5) fprintf(stderr,"A mismatch mask=%d r=%lld d=%d pred=%ld\n",mask,(long long)r,dA[r],pa); badA++; }
      if(dB[r]==pb) okB++; else { if(badB<5) fprintf(stderr,"B mismatch mask=%d r=%lld d=%d pred=%ld\n",mask,(long long)r,dB[r],pb); badB++; }
      if(dA[r]>maxd) maxd=dA[r]; }
    free(dA);free(dB);free(q);
  }
  printf("n=%d label_multisets=%d starts_per_multiset=%lld pairs_checked=%lld targetA_ok=%lld targetB_ok=%lld max_dist=%lld\n",n,ncomp,(long long)N,tot,okA,okB,maxd);
  return (okA==tot&&okB==tot)?0:1;
}
