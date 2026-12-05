-- svc_rbf_infer.vhd -- Stage 2, top of the streaming SVC-RBF inference core
-- Research flag, never a diagnosis, not a medical device.
--
-- CYCLE BUDGET (n_SV = 60, N_FEATURES = 60):
--   IDLE 1 + LOAD 60 + SCALE 61 + 60*(G + EXP 1 + ACC 1) + FINISH 1
--   G = ceil(60/N_LANES).
--   N_LANES=1 (Architecture A): 60*62 + 123 = 3843 cycles = 38.43 us @ 100 MHz
--   N_LANES=8 (Architecture B): 60*10 + 123 =  723 cycles =  7.23 us @ 100 MHz
-- One subject-level vector of 60 selected features is the inference unit.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.weights_pkg.all;

entity svc_rbf_infer is
  generic (
    DATA_W        : integer := 24;   -- raw Q10.14
    INV_W         : integer := 24;   -- inv_scale Q12.12
    SCALED_W      : integer := 16;   -- Q4.11
    SV_W          : integer := 16;   -- support vector Q4.11
    COEF_W        : integer := 16;   -- dual Q8.8
    D2_W          : integer := 40;   -- squared distance accumulator
    T_W           : integer := 17;   -- exponent argument Q5.12
    LUT_W         : integer := 17;   -- kernel Q0.16 (1.0 = 65536)
    LUT_DEPTH_G   : integer := 2049;
    ACC_W         : integer := 48;   -- decision accumulator Q8.24
    N_FEATURES    : integer := 60;
    N_SV_G        : integer := 60;
    N_LANES       : integer := 8;
    ROM_STYLE     : string  := "block";
    INTERPOLATE   : boolean := true;
    SHIFT_SCALED  : integer := 15;
    GAMMA_MULT    : integer := 4546;
    SHIFT_T       : integer := 30;
    LUT_SHIFT     : integer := 5;
    THRESHOLD_Q_G : integer := -814237;
    INTERCEPT_Q_G : integer := -30735621;
    DEBUG_TAPS    : boolean := true   -- set false for fast verification runs
  );
  port (
    clk                : in  std_logic;
    rst                : in  std_logic;                       -- synchronous
    in_valid           : in  std_logic;
    in_ready           : out std_logic;
    in_data            : in  signed(DATA_W-1 downto 0);
    in_last            : in  std_logic;
    out_valid          : out std_logic;
    out_decision_value : out signed(ACC_W-1 downto 0);
    out_decision       : out std_logic;
    busy               : out std_logic;
    error_partial      : out std_logic;
    dbg_state          : out integer range 0 to 6;  -- debug FSM state code
    err_count          : out integer;               -- sticky count of framing errors
    dbg_s2             : out signed(39 downto 0);   -- debug: squared distance
    dbg_t              : out signed(16 downto 0);   -- debug: exponent argument
    dbg_kq             : out unsigned(16 downto 0); -- debug: LUT output
    dbg_scaled0        : out signed(15 downto 0);   -- debug: first scaled feature
    dbg_acc            : out signed(47 downto 0);   -- debug: decision accumulator
    dbg_scaled_min     : out signed(15 downto 0);   -- debug: min scaled feature
    dbg_scaled_max     : out signed(15 downto 0);   -- debug: max scaled feature
    dbg_lane0          : out signed(39 downto 0);   -- debug: lane 0 partial sum
    dbg_laneN          : out signed(39 downto 0);   -- debug: last lane partial sum
    dbg_max_idx        : out integer;               -- debug: index of max scaled feature
    dbg_max_raw        : out signed(23 downto 0);   -- debug: raw of that feature
    dbg_max_mean       : out signed(23 downto 0);   -- debug: mean of that feature
    dbg_max_inv        : out signed(23 downto 0);   -- debug: inv of that feature
    dbg_sat_cnt        : out integer;               -- debug: # features pinned at +/-32767
    dbg_scale_idx      : out integer;               -- debug: scaler index during SCALE
    dbg_scaler_out     : out signed(15 downto 0);   -- debug: raw scaler output
    dbg_sc_cnt         : out integer;               -- debug: scaled_buf write pointer
    dbg_sc_raw         : out signed(23 downto 0);   -- debug: actual raw into scaler
    dbg_sc_mean        : out signed(23 downto 0);   -- debug: actual mean into scaler
    dbg_sc_inv         : out signed(23 downto 0)    -- debug: actual inv into scaler
  );
end entity;

architecture rtl of svc_rbf_infer is
  type raw_buf_t    is array (0 to N_FEATURES-1) of signed(DATA_W-1 downto 0);
  type scaled_buf_t is array (0 to N_FEATURES-1) of signed(SCALED_W-1 downto 0);
  type lane_arr_t   is array (0 to N_LANES-1) of signed(SV_W-1 downto 0);
  type acc_arr_t    is array (0 to N_LANES-1) of signed(D2_W-1 downto 0);
  type sv_rom_t     is array (0 to N_SV_G-1, 0 to N_FEATURES-1) of signed(SV_W-1 downto 0);

  -- Explicit zero initialization avoids metavalue ('U') comparisons at time 0
  -- in strict simulators such as GHDL. Harmless for synthesis.
  signal raw_buf    : raw_buf_t    := (others => (others => '0'));
  signal scaled_buf : scaled_buf_t := (others => (others => '0'));
  signal sv_rom     : sv_array_t   := SV_Q;
  signal lane_x     : lane_arr_t   := (others => (others => '0'));
  signal lane_sv    : lane_arr_t   := (others => (others => '0'));
  signal lane_acc   : acc_arr_t    := (others => (others => '0'));
  signal scaler_out : signed(SCALED_W-1 downto 0);
  signal sc_raw     : signed(DATA_W-1 downto 0);
  signal sc_mean    : signed(DATA_W-1 downto 0);
  signal sc_inv     : signed(INV_W-1 downto 0);
  signal sc_coef    : signed(COEF_W-1 downto 0);
  signal kq         : unsigned(LUT_W-1 downto 0) := (others => '0');
  signal coef_acc   : signed(ACC_W-1 downto 0)   := (others => '0');
  signal s2         : signed(D2_W-1 downto 0)    := (others => '0');
  signal t_comb     : signed(T_W-1 downto 0)     := (others => '0');
  signal f_cnt      : integer range 0 to N_FEATURES;
  signal sv_cnt     : integer range 0 to N_SV_G-1;
  signal grp_cnt    : integer range 0 to (N_FEATURES+N_LANES-1)/N_LANES-1;
  signal scale_en   : std_logic;
  signal scaler_idx : integer range 0 to N_FEATURES-1 := 0;
  signal scale_en_d : std_logic := '0';
  signal sc_cnt     : integer range 0 to N_FEATURES := 0;
  signal lanes_clr  : std_logic;
  signal lanes_en   : std_logic;
  signal exp_en     : std_logic;
  signal coef_en    : std_logic;
  signal coef_clr   : std_logic;   -- clear decision accumulator at vector start
  signal finish_en  : std_logic;
  signal err_cnt_r  : integer := 0;
  signal in_ready_i : std_logic;
  signal err_part_i : std_logic;

  -- ROM_STYLE generic is forwarded to exp_lut; SV ROM style is synthesis-controlled
  -- by the attribute already present in the vendor's context.
  -- Saturation limits are written as small integer literals, not 2**(W-1):
  -- GHDL uses 32-bit integers and 2**47 overflows. The values below are exact.
  constant T_MAX_Q : signed(T_W-1 downto 0) := to_signed(65535, T_W);
  constant T_MIN_Q : signed(T_W-1 downto 0) := to_signed(-65536, T_W);
begin
  in_ready      <= in_ready_i;
  error_partial <= err_part_i;
  scaler_idx <= f_cnt when f_cnt < N_FEATURES else N_FEATURES-1;

  -- controller ------------------------------------------------------------
  ctrl : entity work.svc_controller
    generic map (N_FEATURES => N_FEATURES, N_SV => N_SV_G, N_LANES => N_LANES)
    port map (clk => clk, rst => rst, in_valid => in_valid, in_last => in_last,
      out_valid => out_valid, in_ready => in_ready_i, busy => busy,
      scale_en => scale_en, lanes_clr => lanes_clr, lanes_en => lanes_en,
      exp_en => exp_en, coef_en => coef_en, finish_en => finish_en,
      error_partial => err_part_i, dbg_state => dbg_state,
      feat_cnt => f_cnt, sv_cnt => sv_cnt, grp_cnt => grp_cnt);

  -- sticky framing-error counter (never silent) ---------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        err_cnt_r <= 0;
      elsif err_part_i = '1' then
        err_cnt_r <= err_cnt_r + 1;
      end if;
    end if;
  end process;
  err_count <= err_cnt_r;

  -- debug tap points (for tb_debug_datapath only; no functional effect) ----
  taps_on : if DEBUG_TAPS generate
  dbg_s2      <= s2;
  dbg_t       <= t_comb;
  dbg_kq      <= kq;
  dbg_scaled0 <= scaled_buf(0);
  dbg_acc     <= coef_acc;
  dbg_lane0   <= lane_acc(0);
  dbg_laneN   <= lane_acc(N_LANES-1);
  dbg_scale_idx  <= scaler_idx;
  dbg_scaler_out <= scaler_out;
  dbg_sc_cnt     <= sc_cnt;
  dbg_sc_raw     <= sc_raw;
  dbg_sc_mean    <= sc_mean;
  dbg_sc_inv     <= sc_inv;
  -- min/max over the scaled buffer (debug only)
  process(scaled_buf, raw_buf)
    variable mn  : signed(SCALED_W-1 downto 0);
    variable mx  : signed(SCALED_W-1 downto 0);
    variable mxi : integer := 0;
    variable sc  : integer := 0;
  begin
    mn := scaled_buf(0); mx := scaled_buf(0); mxi := 0; sc := 0;
    for j in 0 to N_FEATURES-1 loop
      if scaled_buf(j) > mx then mx := scaled_buf(j); mxi := j; end if;
      if scaled_buf(j) < mn then mn := scaled_buf(j); end if;
      if scaled_buf(j) = to_signed(32767, SCALED_W) or
         scaled_buf(j) = to_signed(-32768, SCALED_W) then
        sc := sc + 1;
      end if;
    end loop;
    dbg_scaled_min <= mn;
    dbg_scaled_max <= mx;
    dbg_max_idx    <= mxi;
    dbg_max_raw    <= raw_buf(mxi);
    dbg_max_mean   <= resize(MEAN_Q(mxi), DATA_W);
    dbg_max_inv    <= resize(INV_SCALE_Q(mxi), INV_W);
    dbg_sat_cnt    <= sc;
  end process;
  end generate;

  taps_off : if not DEBUG_TAPS generate
    dbg_s2 <= (others => '0');  dbg_t <= (others => '0');
    dbg_kq <= (others => '0');  dbg_scaled0 <= (others => '0');
    dbg_acc <= (others => '0');
    dbg_lane0 <= (others => '0');  dbg_laneN <= (others => '0');
    dbg_scale_idx <= 0;  dbg_scaler_out <= (others => '0');  dbg_sc_cnt <= 0;
    dbg_sc_raw <= (others => '0');  dbg_sc_mean <= (others => '0');
    dbg_sc_inv <= (others => '0');
    dbg_scaled_min <= (others => '0');  dbg_scaled_max <= (others => '0');
    dbg_max_idx <= 0;  dbg_max_raw <= (others => '0');
    dbg_max_mean <= (others => '0');  dbg_max_inv <= (others => '0');
    dbg_sat_cnt <= 0;
  end generate;

  -- raw input buffer -------------------------------------------------------
  process(clk)
  begin
    if rising_edge(clk) then
      if in_ready_i = '1' and in_valid = '1' then
        raw_buf(f_cnt) <= in_data;
      end if;
    end if;
  end process;

  -- scaler (one instance; runs once per feature during SCALE) -------------
  -- Index the arrays into explicit signals in a combinational process rather
  -- than in the port map: avoids non-static-index elaboration ambiguity.
  process(scaler_idx, raw_buf)
  begin
    sc_raw <= raw_buf(scaler_idx);
  end process;
  process(scaler_idx)
  begin
    sc_mean <= resize(MEAN_Q(scaler_idx), DATA_W);
    sc_inv  <= resize(INV_SCALE_Q(scaler_idx), INV_W);
  end process;

  sc : entity work.scaler_stage
    generic map (DATA_W => DATA_W, INV_W => INV_W, SCALED_W => SCALED_W,
                 SHIFT_SCALED => SHIFT_SCALED)
    port map (clk => clk, rst => rst, en => scale_en,
      raw => sc_raw, mean => sc_mean, inv => sc_inv, scaled => scaler_out);

  -- registered scaler output -> scaled buffer (one-cycle pipeline) --------
  process(clk)
  begin
    if rising_edge(clk) then
      scale_en_d <= scale_en;
      if scale_en = '1' and f_cnt = 0 then sc_cnt <= 0; end if;
      if scale_en_d = '1' then
        scaled_buf(sc_cnt) <= scaler_out;
        if sc_cnt < N_FEATURES-1 then sc_cnt <= sc_cnt + 1; end if;
      end if;
    end if;
  end process;

  -- lane inputs: N_LANES features of the CURRENT support vector -----------
  process(grp_cnt, sv_cnt, scaled_buf, sv_rom)
    variable j : integer;
  begin
    for k in 0 to N_LANES-1 loop
      j := grp_cnt*N_LANES + k;
      if j < N_FEATURES then
        lane_x(k)  <= scaled_buf(j);
        lane_sv(k) <= sv_rom(sv_cnt, j);
      else
        lane_x(k)  <= (others => '0');
        lane_sv(k) <= (others => '0');
      end if;
    end loop;
  end process;

  -- N_LANES squared-distance units ----------------------------------------
  gen_lanes : for k in 0 to N_LANES-1 generate
  begin
    sq : entity work.sq_dist_mac
      generic map (SV_W => SV_W, ACC_W => D2_W)
      port map (clk => clk, rst => rst, clr => lanes_clr, en => lanes_en,
                x => lane_x(k), sv => lane_sv(k), acc => lane_acc(k));
  end generate;

  -- sum of lane partial sums (integer addition: associative -> bit-exact) -
  process(lane_acc)
    variable sum_v : signed(D2_W-1 downto 0) := (others => '0');
  begin
    sum_v := (others => '0');
    for k in 0 to N_LANES-1 loop
      sum_v := sum_v + lane_acc(k);
    end loop;
    s2 <= sum_v;
  end process;

  -- t = gamma * d2 >> SHIFT_T, saturate to T_W ----------------------------
  process(s2)
    variable prod_v : signed(D2_W+31 downto 0);
    variable sh_v   : signed(D2_W+31 downto 0);
  begin
    prod_v := s2 * to_signed(GAMMA_MULT, 32);
    sh_v   := shift_right(prod_v, SHIFT_T);
    if sh_v > to_signed(2**(T_W-1)-1, sh_v'length) then
      t_comb <= T_MAX_Q;
    elsif sh_v < -to_signed(2**(T_W-1), sh_v'length) then
      t_comb <= T_MIN_Q;
    else
      t_comb <= resize(sh_v, T_W);
    end if;
  end process;

  -- exp(-t) ROM + interpolation -------------------------------------------
  ex : entity work.exp_lut
    generic map (T_W => T_W, LUT_W_G => LUT_W, LUT_DEPTH_G => LUT_DEPTH_G,
                 LUT_SHIFT => LUT_SHIFT, INTERPOLATE => INTERPOLATE,
                 ROM_STYLE_G => ROM_STYLE)
    port map (clk => clk, rst => rst, en => exp_en, t => t_comb, k_out => kq);

  -- coefficient MAC -------------------------------------------------------
  -- Index DUAL_Q in a process (not in the port map) to avoid the same
  -- non-static-index elaboration ambiguity that affected the scaler.
  process(sv_cnt)
  begin
    sc_coef <= resize(DUAL_Q(sv_cnt), COEF_W);
  end process;

  -- Clear coef_acc once per vector at the first SCALE cycle (f_cnt=0), before
  -- any ACC accumulation. Golden starts acc=0 for every vector.
  coef_clr <= '1' when (scale_en = '1' and f_cnt = 0) else '0';

  cm : entity work.coef_mac
    generic map (COEF_W => COEF_W, LUT_W => LUT_W, ACC_W => ACC_W)
    port map (clk => clk, rst => rst, clr => coef_clr, en => coef_en,
              coef => sc_coef, kq => kq, acc => coef_acc);

  -- FINISH: add intercept, saturate, compare ------------------------------
  process(clk)
    variable total_v : signed(ACC_W-1 downto 0);
  begin
    if rising_edge(clk) then
      if rst = '1' then
        out_decision_value <= (others => '0');
        out_decision <= '0';
      elsif finish_en = '1' then
        total_v := coef_acc + to_signed(INTERCEPT_Q_G, ACC_W);
        -- total_v is already ACC_W bits wide, so it is always inside the
        -- signed range; the golden sat() at this width is therefore a no-op.
        out_decision_value <= total_v;
        if total_v > to_signed(THRESHOLD_Q_G, ACC_W) then
          out_decision <= '1';
        else
          out_decision <= '0';
        end if;
      end if;
    end if;
  end process;

end architecture;
