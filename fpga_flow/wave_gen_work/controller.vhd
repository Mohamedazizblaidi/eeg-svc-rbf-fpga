-- controller.vhd -- Stage 2
-- Research flag, never a diagnosis, not a medical device.
-- FSM: IDLE -> LOAD(60) -> SCALE(61) -> [SV_LOOP(G) -> EXP(1) -> ACC(1)] x 60 -> FINISH(1) -> IDLE
-- G = ceil(N_FEATURES/N_LANES). G=60 for N_LANES=1 (Architecture A, 3843 cycles);
-- G=8 for N_LANES=8 (Architecture B, 723 cycles). At 100 MHz: 38.4 us / 7.23 us.
-- Partial/incomplete vectors are discarded with error_partial pulsed and out_valid kept low.
library ieee;
use ieee.std_logic_1164.all;

entity svc_controller is
  generic (
    N_FEATURES : integer := 60;
    N_SV       : integer := 60;
    N_LANES    : integer := 8
  );
  port (
    clk          : in  std_logic;
    rst          : in  std_logic;                 -- synchronous
    in_valid     : in  std_logic;
    in_last      : in  std_logic;
    out_valid    : out std_logic;
    in_ready     : out std_logic;
    busy         : out std_logic;
    scale_en     : out std_logic;
    lanes_clr    : out std_logic;
    lanes_en     : out std_logic;
    exp_en       : out std_logic;
    coef_en      : out std_logic;
    finish_en    : out std_logic;
    error_partial: out std_logic;
    dbg_state    : out integer range 0 to 6;   -- debug: FSM state code
    feat_cnt     : out integer range 0 to N_FEATURES;
    sv_cnt       : out integer range 0 to N_SV-1;
    grp_cnt      : out integer range 0 to (N_FEATURES+N_LANES-1)/N_LANES-1
  );
end entity;

architecture rtl of svc_controller is
  type state_t is (IDLE, LOAD, SCALE, SV_LOOP, EXP, ACC, FINISH);
  signal state : state_t := IDLE;
  signal f_cnt : integer range 0 to N_FEATURES := 0;
  signal s_cnt : integer range 0 to N_SV-1 := 0;
  signal g_cnt : integer range 0 to (N_FEATURES+N_LANES-1)/N_LANES-1 := 0;
  constant G : integer := (N_FEATURES+N_LANES-1)/N_LANES;
begin
  process(clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        state <= IDLE; f_cnt <= 0; s_cnt <= 0; g_cnt <= 0;
        out_valid <= '0'; error_partial <= '0';
      else
        error_partial <= '0';
        case state is
          when IDLE =>
            out_valid <= '0'; f_cnt <= 0; s_cnt <= 0; g_cnt <= 0;
            if in_valid = '1' then
              -- ROOT CAUSE FIX: count the FIRST accepted feature here. Previously
              -- IDLE accepted it without incrementing f_cnt, so the 60th feature
              -- arrived with f_cnt=58 and the LOAD "in_last and f_cnt/=59" path
              -- discarded the whole vector (error_partial=1, back to IDLE).
              f_cnt <= 1; state <= LOAD;
            end if;
          when LOAD =>
            if in_valid = '1' then
              if in_last = '1' and f_cnt /= N_FEATURES-1 then
                error_partial <= '1'; state <= IDLE; f_cnt <= 0;
              elsif f_cnt = N_FEATURES-1 then
                state <= SCALE; f_cnt <= 0;
              else
                f_cnt <= f_cnt + 1;
              end if;
            end if;
          when SCALE =>
            if f_cnt = N_FEATURES then
              f_cnt <= 0; g_cnt <= 0; s_cnt <= 0; state <= SV_LOOP;
            else
              f_cnt <= f_cnt + 1;
            end if;
          when SV_LOOP =>
            if g_cnt = G-1 then
              state <= EXP;
            else
              g_cnt <= g_cnt + 1;
            end if;
          when EXP =>
            state <= ACC;
          when ACC =>
            if s_cnt = N_SV-1 then
              state <= FINISH;
            else
              s_cnt <= s_cnt + 1; g_cnt <= 0; state <= SV_LOOP;
            end if;
          when FINISH =>
            out_valid <= '1'; state <= IDLE;
        end case;
      end if;
    end if;
  end process;

  in_ready  <= '1' when state = IDLE or state = LOAD else '0';
  busy      <= '0' when state = IDLE else '1';
  scale_en  <= '1' when state = SCALE and f_cnt < N_FEATURES else '0';
  lanes_en  <= '1' when state = SV_LOOP else '0';
  lanes_clr <= '1' when (state = ACC) or (state = SCALE and f_cnt = N_FEATURES) else '0';
  exp_en    <= '1' when state = EXP else '0';
  coef_en   <= '1' when state = ACC else '0';
  finish_en <= '1' when state = FINISH else '0';
  feat_cnt <= f_cnt; sv_cnt <= s_cnt; grp_cnt <= g_cnt;
  dbg_state <= state_t'pos(state);
end architecture;
