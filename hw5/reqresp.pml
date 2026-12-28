#ifndef NREQ
#define NREQ 3
#endif
#ifndef MAXR
#define MAXR 2
#endif
#ifndef SEQ
#define SEQ 4
#endif

mtype = { IDLE, WAIT, DONE, FAIL };

chan req = [1] of { byte, byte };
chan ack = [1] of { byte, byte };

mtype cst = IDLE;
byte cur = 0;
byte round = 0;
byte retries = 0;
bool served = false;
bool stale = false;

#define send_req  if :: req!cur,round :: skip fi

active proctype Client()
{
    byte s, r;
    do
    :: round < NREQ ->
        atomic { cst = WAIT; retries = 0; served = false };
        send_req;
        do
        :: ack?s,r ->
            if
#ifdef BUG_NOSEQ
            :: true ->
#else
            :: s == cur ->
#endif
                atomic { stale = (r != round); cst = DONE };
                break
            :: else -> skip
            fi
#ifdef BUG_NOLIMIT
        :: true -> send_req
#else
        :: retries < MAXR -> retries++; send_req
        :: retries == MAXR -> cst = FAIL; break
#endif
        od;
        atomic { cur = (cur + 1) % SEQ; round++; cst = IDLE }
    :: else -> break
    od
}

active proctype Server()
{
    byte s, r;
end:
    do
    :: atomic {
           req?s,r;
           if
           :: r == round -> served = true
           :: else -> skip
           fi
       };
       if :: ack!s,r :: skip fi
    od
}

ltl answer_after_request { [] ((cst == DONE) -> served) }

ltl no_stale { [] !stale }

ltl retry_bound { [] (retries <= MAXR) }

ltl fail_only_after_retries { [] ((cst == FAIL) -> (retries == MAXR)) }

ltl finish { [] ((cst == WAIT) -> <> (cst == DONE || cst == FAIL)) }

ltl always_answered { [] ((cst == WAIT) -> <> (cst == DONE)) }
