// SPDX-License-Identifier: Apache-2.0
// One shared object per plan and process. Its index lives until process exit.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef int32_t I;
typedef int64_t L;
enum { bins = 60 * 89 };

#ifdef JOIN
typedef struct { L paid, members, seen; } Cell;
typedef struct { I key, row; } Hit;
static Cell base[bins];
static I *head, *next;
static Hit *hits;
static size_t used, capacity;

static int emit(Cell *cells, I key, I row, L *money, int save) {
    if (save) {
        if (used == capacity) {
            capacity = capacity ? capacity * 2 : 4096;
            Hit *tmp = realloc(hits, capacity * sizeof(Hit));
            if (!tmp) return -1;
            hits = tmp;
        }
        hits[used++] = (Hit){key, money ? row : -1};
    } else if (money) {
        cells[key].paid += money[row];
        cells[key].seen = 1;
    } else cells[key].members++;
    return 0;
}

static int join(Cell *cells, void **p, size_t n, int offset, int save) {
    I *county=p[2], *lo=p[3], *hi=p[4];
    I *robot=p[offset], *day=p[offset+1], *month=p[offset+2];
    L *money = offset == 12 ? NULL : p[offset+3];
    for (size_t i=0; i<n; i++) {
        int found=0, key=month[i]*89;
        for (I k=head[robot[i]]; k>=0; k=next[k]) {
            if (day[i] >= lo[k] && day[i] < hi[k]) {
                if (emit(cells, key+1+county[k], i, money, save)) return -1;
                found=1;
            }
        }
        if (!found && emit(cells, key, i, money, save)) return -1;
    }
    return 0;
}
#endif

int scan(int init, size_t nr, void **p, size_t *n, L *out) {
    int rows=0;
#ifdef GROUP
    I *cat=p[0], *year=p[1], *status=p[2];
    L *paid=p[3], sums[20]={0}, counts[20]={0};
    static I *keys;
    if (init) {
        if (DEEP) {
            keys=calloc(n[0]+1, sizeof(I));
            if (!keys) return -1;
            for (size_t i=0; i<n[0]; i++)
                keys[i]=status[i]==VALUE ? -1 : cat[i]*5+year[i]-2022;
        }
        return 0;
    }
    for (size_t i=0; i<n[0]; i++) {
        I k=DEEP ? keys[i] : (status[i]==VALUE ? -1 : cat[i]*5+year[i]-2022);
        if (k>=0) { sums[k]+=paid[i]; counts[k]++; }
    }
    for (int k=0; k<20; k++) if (counts[k]) {
        *out++=k/5; *out++=2022+k%5; *out++=sums[k]; *out++=counts[k]; rows++;
    }
#else
    I *r=p[0], *attr=p[1], *c=p[2], *lo=p[3], *hi=p[4], *ok=p[5], *held=p[6];
#ifdef WINNER
    I *seq=p[7];
    static I *best, *eligible;
    static size_t count;
    if (init) {
        best=calloc(nr, sizeof(I));
        eligible=calloc(n[0]+1, sizeof(I));
        if (!best || !eligible) return -1;
        if (DEEP) for (size_t i=0; i<n[0]; i++)
            if (!attr[i] && !held[i] && lo[i]<=VALUE && VALUE<hi[i]) eligible[count++]=i;
        return 0;
    }
    memset(best, -1, nr*sizeof(I));
    for (size_t k=0; k<(DEEP ? count : n[0]); k++) {
        I i=DEEP ? eligible[k] : (I)k;
        if (!DEEP && (attr[i] || held[i] || lo[i]>VALUE || VALUE>=hi[i])) continue;
        I j=best[r[i]];
        if (j<0 || ok[i]>ok[j] || (ok[i]==ok[j] &&
            (lo[i]>lo[j] || (lo[i]==lo[j] && seq[i]>seq[j])))) best[r[i]]=i;
    }
    L counts[178]={0};
    for (size_t k=0; k<nr; k++) {
        I j=best[k];
        if (j>=0) counts[(c[j]+1)*2+ok[j]]++;
    }
    for (int k=0; k<178; k++) if (counts[k]) {
        *out++=k/2-1; *out++=k%2; *out++=counts[k]; rows++;
    }
#else
    Cell cells[bins]={0};
    if (init) {
        head=calloc(nr, sizeof(I));
        next=calloc(n[0]+1, sizeof(I));
        if (!head || !next) return -1;
        memset(head, -1, nr*sizeof(I));
        for (size_t i=0; i<n[0]; i++) if (attr[i]==VALUE && !held[i] && ok[i] && c[i]>=0) {
            next[i]=head[r[i]]; head[r[i]]=i;
        }
        if (DEEP || REFRESH) {
            if (join(base,p,n[8],8,DEEP) || join(base,p,n[12],12,DEEP)) return -1;
        }
        if (!REFRESH || !DEEP) return 0;
    }
    if (REFRESH && !init) {
        memcpy(cells, base, sizeof base);
        if (join(cells,p,n[15],15,0)) return -1;
    } else if (DEEP) {
        L *paid=p[11];
        for (size_t k=0; k<used; k++) {
            Hit h=hits[k];
            if (h.row<0) cells[h.key].members++;
            else { cells[h.key].paid+=paid[h.row]; cells[h.key].seen=1; }
        }
        if (init) { memcpy(base,cells,sizeof base); return 0; }
    } else if (join(cells,p,n[8],8,0) || join(cells,p,n[12],12,0)) return -1;
    for (int k=0; k<bins; k++) if (cells[k].seen || cells[k].members) {
        *out++=k/89; *out++=k%89-1; *out++=cells[k].paid; *out++=cells[k].members; rows++;
    }
#endif
#endif
    return rows;
}
